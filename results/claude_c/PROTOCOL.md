# Session-model protocol, C mode

Written 2026-11-26, before any C-mode run.

Goal: the same 39 functions and the same loop as `results/claude/` (assembly mode), but the
model writes C instead of assembly. That gives three numbers per function, measured by the
same harness: clang -O3 on the original, clang -O3 on the AI's C, and the AI's assembly.

## What changes from assembly mode
- Driver: `results/claude/session_driver.py ... --target c`.
- The model sees `SYSTEM_PROMPT_C` and `initial_prompt(spec, clang -O3 asm, "c")`, then the
  feedback from `agent._feedback(v, "c")` / `agent._timing_feedback`.
- The C is taken from the reply by `extract_c`. It is linted (header whitelist, no asm,
  pragmas or other directives), compiled with the same clang -O3 as the baseline, and the
  compiled assembly goes through the unchanged `verify()`: tests, 10,000 fuzzed inputs, Z3.
- Output: replies in `replies/`, state in `state/`, best C in `best/`, rounds in
  `session.db` (model `claude-opus-5-5-session`, experiment `session/loop-c`).

## Unchanged
Everything else in `results/claude/PROTOCOL.md`: `configs/default.yaml` unchanged (max 5
rounds, patience 2, min_gain 2%), one reply per round saved before it is checked, reply hashes
recorded, the same function order (batches 1 to 8), one check at a time under
`taskpolicy -c utility`, about 90 s rest between functions, at most 20 minutes per session.

## Known limits
- The model is not cold. It has seen its own assembly for all 39 functions, and in
  `results/c_vs_asm/` it already wrote C for `fib_mod`, `sum_digits`, `reverse_digits`,
  `isqrt` and `argmax`. As in assembly mode, this does not change the speed or correctness
  numbers, which measure the submitted code itself.
- The C-vs-asm comparison uses timings from different sessions; for a head-to-head number,
  re-time both best versions together (as `results/c_vs_asm/compare.py` does).
