# ArmTune Project Spec

Nov 1, 2026

## Overview

ArmTune is an AI agent that takes a small C function and tries to write faster ARM64
assembly than `clang -O3`, checking every attempt for correctness before trusting it.

**In plain words:** the compiler translates C into machine instructions using fixed rules.
ArmTune asks an LLM to find a faster version, then tests it, proves it where possible,
times it, and feeds any failure back to the LLM to retry.

**Goal:** a working tool, a benchmark of 30–50 C functions, and experiment results
answering one question: how much do multi-round feedback and stronger verification
improve LLM-generated assembly?

**What's new compared with prior work (SuperCoder, Stanford 2025):**

- SuperCoder gave the model one attempt. ArmTune runs a multi-round agent loop with
  compiler errors, failing inputs and timing as feedback.
- SuperCoder checked correctness with test cases only. ArmTune adds random fuzzing
  and SMT proof (Z3) for small functions, and reports how many test-passing outputs
  were actually wrong.
- Target is ARM64 on Apple Silicon, so it runs on a MacBook with no GPU.

**Key design rule:** the LLM's output is never trusted. A candidate counts only after it
passes every check.

## Tech stack

Everything runs locally on an Apple Silicon Mac (macOS, arm64) except the LLM API calls.

| Layer | Tool | Why |
|---|---|---|
| Language | Python 3.11+ | Orchestrator, harness, analysis |
| Package manager | uv (or pip + venv) | Fast, reproducible installs |
| Compiler / assembler | Apple clang (Xcode Command Line Tools) | Baseline -O0/-O2/-O3 assembly, assemble candidates |
| Calling native code | ctypes + shared libraries (.dylib) | Run original C and candidate assembly from Python |
| LLM access | Anthropic / OpenAI SDK behind one adapter | Swap models for comparison |
| Fuzzing | Hypothesis + custom random generators | Thousands of random inputs per function |
| Formal check | Z3 (z3-solver) | Prove equivalence for small integer functions |
| Timing | C timing harness using mach_absolute_time, many repeats, median | Stable speed measurement |
| Storage | SQLite (or JSONL) | Every attempt, result and cost logged |
| Analysis | pandas + matplotlib | Tables and charts for the report |
| Demo UI (optional) | Streamlit | Paste C, watch rounds, see speedup |
| Testing | pytest | Tests for the harness itself |
| Config | YAML + pydantic | Models, rounds, budgets per experiment |

**Not needed:** GPU, Docker, cloud servers.

## Repo structure

One Python package, one benchmark folder, one results folder. The coding agent should
create exactly this layout.

```
armtune/
├── README.md
├── CLAUDE.md               # rules for the coding agent (see last section)
├── pyproject.toml
├── configs/
│   └── default.yaml        # model, max rounds, fuzz count, timing repeats
├── benchmarks/
│   ├── functions/          # one .c file per function
│   │   └── popcount.c
│   ├── specs/              # one .yaml per function: signature, input ranges, tests
│   │   └── popcount.yaml
│   └── baselines/          # generated clang -O0/-O2/-O3 .s files
├── armtune/
│   ├── build.py            # compile C, assemble .s, build .dylib
│   ├── runner.py           # load .dylib via ctypes, call functions
│   ├── verify/
│   │   ├── tests.py        # fixed unit tests
│   │   ├── fuzz.py         # random input comparison
│   │   └── smt.py          # Z3 equivalence for small functions
│   ├── bench.py            # timing harness, median of N runs
│   ├── llm.py              # model adapter + prompt templates
│   ├── agent.py            # the multi-round loop
│   ├── store.py            # SQLite logging of every attempt
│   └── cli.py              # `armtune run`, `armtune bench`, `armtune report`
├── experiments/
│   └── run_all.py          # runs every experiment config
├── analysis/
│   └── report.py           # charts + tables from SQLite
├── app/
│   └── demo.py             # optional Streamlit demo
├── results/                # db, charts, best .s files
└── tests/                  # pytest for the harness itself
```

## System workflow

Each function runs through one loop: the agent proposes assembly, three checks judge it,
and every failure goes back to the agent as feedback.

```
C function + test spec
        │
clang -O3 baseline assembly
        │
LLM agent writes ARM64 assembly  ◄──── retry, up to N rounds ────┐
        │                                                        │
Check 1: assembles with clang ── fail ──►  Feedback to the agent ─┘
        │ pass                             - assembler error text
Check 2: tests + fuzz + Z3 match ─ fail ─► - failing input: expected vs got
        │ pass                             - speed gap vs clang -O3
Check 3: faster than clang -O3? ─ slower ─►
        │ yes
Save best verified version + log
```

1. Load the C function and its spec; build the clang -O3 baseline.
2. Prompt the agent with the C source and the baseline assembly. Starting from the
   baseline matters: SuperCoder's correctness collapsed without it.
3. Assemble the candidate. On error, send the error text back.
4. Compare against the original on fixed tests, 10,000 fuzzed inputs, and a Z3 proof where
   possible. On mismatch, send the failing input back.
5. Time it against clang -O3. If slower, send the gap back and ask for a faster version.
6. Keep the best correct, fastest version. Stop after N rounds or 2 rounds with no gain,
   and log everything.

## Task list

Six phases, about one week each. Give the coding agent one phase at a time and do not
start the next until the phase's "Done when" check passes.

### Phase 1 — Benchmark and build harness

- [ ] Set up repo, pyproject.toml, pytest, configs/default.yaml
- [ ] Write 30–50 small C functions in 5 categories: arithmetic, branches, loops, arrays, bit
      manipulation (e.g. popcount, gcd, clamp, sum_array, max_array, reverse_bits,
      is_power_of_two)
- [ ] Restrict signatures to integer and pointer-to-integer-array arguments, integer return
- [ ] Write a .yaml spec per function: signature, input ranges, 5–10 hand-written test cases
- [ ] build.py: compile each C file at -O0, -O2, -O3 to .s and to .dylib
- [ ] runner.py: load a .dylib with ctypes and call the function by name

**Done when:** `armtune bench --baseline` builds every function and calls each at -O3 with
correct test outputs.

### Phase 2 — Verification and timing

- [ ] tests.py: run fixed test cases on original vs candidate
- [ ] fuzz.py: compare original vs candidate on 10,000 random inputs, including edge values
      (0, -1, INT_MIN, INT_MAX, empty arrays)
- [ ] Return the first failing input as a readable counterexample
- [ ] Run candidates in a subprocess with a timeout so a crash or infinite loop cannot kill the run
- [ ] bench.py: time each version with many repeats, report median ns per call
- [ ] Handcraft one wrong .s file and confirm it is caught

**Done when:** a correct candidate passes, a broken one fails with a counterexample, and
timing varies less than 5% across reruns.

### Phase 3 — Agent loop

- [ ] llm.py: one adapter for 2+ model providers, logging tokens and cost
- [ ] Prompt template: C source + clang -O3 assembly + ARM64 calling-convention notes +
      "return only assembly"
- [ ] agent.py: loop up to N rounds: generate → assemble → tests → fuzz → time
- [ ] Feedback per failure: assembler error text, failing input with expected vs got, or
      "correct but X% slower"
- [ ] Keep the best correct, fastest candidate; stop early when no improvement for 2 rounds
- [ ] store.py: log every attempt (function, model, round, status, speedup, tokens) to SQLite
- [ ] Single-shot mode (rounds = 1) for comparison

**Done when:** `armtune run popcount` completes, logs every round, and outputs a verified
.s file or a clear failure.

### Phase 4 — Formal verification

- [ ] smt.py: for small loop-free integer functions, encode both versions and ask Z3 to prove
      equivalence
- [ ] Mark each result: proved / tested-only / failed
- [ ] Re-check every "tests passed" result with fuzzing + SMT to count false passes

**Done when:** at least the loop-free functions get a proved/not-proved verdict.

### Phase 5 — Experiments and analysis

- [ ] experiments/run_all.py runs every config in the Experiments section
- [ ] analysis/report.py makes the tables and charts
- [ ] Save 3–5 best "agent beat clang" examples side by side

**Done when:** one command regenerates every chart from the database.

### Phase 6 — Polish and write-up

- [ ] README: what it is, results headline, how to run
- [ ] Optional Streamlit demo
- [ ] Paper or technical report, 2-minute demo video

**Done when:** a fresh clone runs end to end with one setup command.

## Experiments and outputs

Five experiments, each answering one question with one chart or table.

| # | Question | Compare | Output |
|---|---|---|---|
| 1 | Does feedback help? | Single-shot vs agent loop | Correct-and-faster rate, bar chart |
| 2 | How many rounds are worth it? | Rounds 1, 3, 5, 10 | Correctness and speedup vs rounds, line chart |
| 3 | Are tests enough? | Tests-only vs fuzz vs SMT | % of test-passing outputs actually wrong |
| 4 | Where does the agent win? | 5 function categories | Win / tie / loss vs clang -O3 per category |
| 5 | Which model, at what cost? | 2–3 models | Speedup and tokens per verified function |

**Final deliverables:**

- GitHub repo with the `armtune` CLI
- Benchmark set: C functions, specs, clang baselines
- SQLite database of every attempt + generated charts
- 3–5 side-by-side examples where the agent beat clang
- Report or paper, README, 2-minute demo video

**Headline sentence to aim for:** "With feedback, the agent produced correct, faster code
for X% of functions vs Y% single-shot, and stronger verification caught Z% of outputs
that passed tests but were wrong."

## Handing this to a coding agent

Export this doc as Markdown, save it in the repo as `SPEC.md`, and add a short `CLAUDE.md`
with the rules below. Then prompt one phase at a time.

**Rules for the coding agent (put in CLAUDE.md):**

1. Read SPEC.md before every task. Follow the repo structure exactly.
2. Work on one phase only. Stop when its "Done when" check passes and report.
3. Write pytest tests for every module in armtune/ before moving on.
4. Never mark an LLM-generated assembly result as correct without running verification.
5. Run all candidate code in a subprocess with a timeout.
6. Keep API keys in a .env file; never commit it.
7. Target macOS arm64 with Apple clang only. Check `uname -m` returns arm64.
8. Small commits with clear messages, one per task.

**First prompt to give it:**

```
Read SPEC.md and CLAUDE.md. Start Phase 1 only.
Create the repo structure, write 10 benchmark C functions
(2 per category) with their .yaml specs, then build.py and runner.py.
Stop when `armtune bench --baseline` passes for those 10,
and show me the output.
```

After Phase 1 works on 10 functions, ask it to expand to 30–50, then move to Phase 2 with
a similar prompt.

**Prerequisites on your Mac:** `xcode-select --install` (for clang), Python 3.11+, and an
LLM API key.
