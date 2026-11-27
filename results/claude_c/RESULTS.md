# Session-model results, C mode (Claude in Claude Code writes C)

Rules: [PROTOCOL.md](PROTOCOL.md). Every number is the harness's own. The C was compiled
with clang -O3, the compiled assembly was verified (tests, 10,000 fuzzed inputs, Z3), and
then it was timed against clang -O3 on the original. The asm-mode numbers come from
`results/claude/` (a different session, so differences under about 10% are noise).
Runs: batch 1 on 2026-11-27 in one turn; batches 2–8 the same day, back to back.

## All 39 functions

| Function | Category | C mode | Verdict | Rounds | Asm mode |
|---|---|---|---|---|---|
| `abs_diff` | arithmetic | 1.00x | proved | 3 | 1.00x |
| `argmax` | arrays | **5.79x** | tested-only | 5 | 3.83x |
| `bswap32` | bits | 1.00x | proved | 3 | 1.00x |
| `bucket` | branches | 1.00x | proved | 3 | 0.99x |
| `collatz_steps` | loops | **30.81x** | tested-only | 5 | 1.76x |
| `avg_floor` | arithmetic | 1.00x | proved | 3 | 1.00x |
| `count_equal` | arrays | 1.10x | tested-only | 4 | 1.35x |
| `clz32` | bits | 6.38x | proved | 3 | 6.47x |
| `char_class` | branches | **2.78x** | tested-only | 5 | 2.02x |
| `count_digits` | loops | 3.63x | proved | 5 | 3.47x |
| `div_round_up` | arithmetic | 1.00x | tested-only | 4 | 1.00x |
| `is_sorted` | arrays | 2.05x | tested-only | 3 | 2.12x |
| `ctz32` | bits | 2.75x | proved | 3 | 2.75x |
| `clamp` | branches | 1.00x | proved | 3 | 1.00x |
| `fib_mod` | loops | **8455x** | tested-only | 5 | 1018x |
| `iabs` | arithmetic | 1.00x | proved | 3 | 1.00x |
| `max_array` | arrays | 1.51x | tested-only | 5 | 1.60x |
| `is_power_of_two` | bits | 2.84x | proved | 3 | 2.85x |
| `is_leap_year` | branches | 1.45x | tested-only | 3 | 1.46x |
| `gcd` | loops | **1.63x** | tested-only | 5 | 1.32x |
| `mod_floor` | arithmetic | 1.00x | proved | 3 | 1.00x |
| `max_subarray` | arrays | 1.87x | tested-only | 3 | 1.87x |
| `next_power_of_two` | bits | 9.50x | proved | 3 | 9.41x |
| `max3` | branches | 1.32x * | proved | 3 | 1.00x |
| `isqrt` | loops | 8.68x | tested-only | 3 | 8.66x |
| `mul_hi_u32` | arithmetic | 1.00x | proved | 3 | 1.00x |
| `min_array` | arrays | 1.52x | tested-only | 3 | 1.60x |
| `parity` | bits | 9.63x | proved | 3 | 9.70x |
| `median3` | branches | 1.00x | proved | 3 | 1.00x |
| `pow_u32` | loops | **5.04x** | tested-only | 5 | 2.19x |
| `poly_eval` | arithmetic | 1.00x | proved | 3 | 1.00x |
| `sum_abs` | arrays | 1.44x | tested-only | 4 | **1.82x** |
| `reverse_bits` | bits | 1.00x | proved | 3 | 1.00x |
| `sign` | branches | 1.00x | proved | 3 | 1.00x |
| `reverse_digits` | loops | **2.77x** | tested-only | 4 | 2.31x |
| `sat_add` | arithmetic | 1.00x | proved | 3 | 1.00x |
| `sum_array` | arrays | 1.19x | tested-only | 3 | **1.57x** |
| `triangle_type` | branches | 1.74x | proved | 5 | 1.64x |
| `sum_digits` | loops | **3.33x** | tested-only | 3 | 3.01x |

\* `max3`: the compiled code is the same four instructions as clang's, so 1.32x is a
measurement artifact (probably code placement), not a real gain. Treat it as a tie.

**Totals**
- 139 rounds. Every round compiled, and only one was wrong: `count_equal` round 3, where an
  edit dropped a loop's `i += 16`. The fixed tests caught it, and the next round fixed it.
- Faster than clang -O3 (by more than 2%): 25 of 39 in C mode, 24 of 39 in asm mode.
- Proved equal by Z3: 21 in C mode, 21 in asm mode.
- Geometric mean of the speedups: C 2.48x, asm 2.10x. Without the two outliers
  (`fib_mod`, `collatz_steps`): C 1.86x, asm 1.78x.

## Proved after the run by checking every input (2026-11-27)

Z3 couldn't prove these (loops too long, or tables built at runtime), but each takes one
number, so `armtune exhaust` compared the best C with the original on **every** input in the
spec's range. That is a complete proof. Each candidate first passed the usual checks, then
ran in a locked-down child process (time limit, CPU cap, empty environment, no file
writes). Functions that build a table on the first call were checked twice, ascending and
descending in fresh processes, and their table had to be identical after the first call and
at the end of both passes.

| Function | C-mode speedup | Inputs checked | Time | Table built at runtime |
|---|---|---|---|---|
| `fib_mod` | 8455x | 100,001 | 18s | yes (both orders) |
| `collatz_steps` | 30.81x | 1,000,000 | 1s | yes (both orders) |
| `isqrt` | 8.68x | 4,294,967,296 | 86s | no |
| `sum_digits` | 3.33x | 4,294,967,296 | 142s | yes (both orders) |
| `reverse_digits` | 2.77x | 4,294,967,296 | 147s | yes (both orders) |
| `is_leap_year` | 1.45x | 4,294,967,296 | 9s | no |

With these and `char_class` (string tables, below), 28 of 39 best C versions are now proved:
21 by Z3 in the run, `char_class` by Z3 afterwards, and 6 by exhaustive checking. The ones
still tested-only take two full 32-bit numbers (`pow_u32`, `gcd`, `div_round_up`: 2^64
inputs, too many to enumerate) or arrays (`argmax`, `count_equal`, `is_sorted`, `max_array`,
`max_subarray`, `min_array`, `sum_abs`, `sum_array`).

## What it shows

1. **Where a better algorithm exists, C wins, often by a lot.** In these 7 functions the C
   found a different algorithm: `collatz_steps` (13-step jump table, 30.8x vs 1.76x),
   `fib_mod` (constant-time table formula, 8455x vs 1018x), `pow_u32` (powers of 5 plus a
   binomial series, 5.0x vs 2.2x), `gcd` (one divide, then binary GCD), `reverse_digits`
   and `sum_digits` (digit tables), and `char_class` (branchless lookup). These algorithms
   use tables and multi-step math, which are easy to write in C and painful to write by
   hand in assembly.
2. **Hand assembly still wins on tight NEON array loops.** `sum_array`, `sum_abs` and
   `count_equal` were 20–30% faster in asm mode. There, the instruction choice and
   scheduling are the whole gain, and clang's code from my intrinsics wasn't as good as
   the assembly I wrote by hand.
3. **Where clang's code is already minimal, both modes tie.** That covers 15 functions:
   all 8 arithmetic ones, plus `bswap32`, `reverse_bits`, `bucket`, `clamp`, `sign`,
   `median3` and `max3`.

So: write C for the algorithm, then use assembly as an optional polish step for hot
array loops. That matches the conclusion of `results/c_vs_asm/`.

## Things to fix in ArmTune that this exposed

- **String tables (fixed after this run).** `char_class` was tested-only because the lifter
  didn't model `.asciz`, which clang uses for a byte table ending in 0. The lifter now
  reads `.ascii`/`.asciz`/`.string`, and a test checks that its bytes match what Apple's
  assembler emits. Re-verifying `best/char_class.c` gives **proved**. The logged run keeps
  its original tested-only verdict. `.zerofill` (the lazily built tables in
  `reverse_digits` and `sum_digits`) is writable data and stays unmodelled.
- **The 2% "improved" threshold is inside the timing noise.** Resubmitting the same code
  sometimes counted as an improvement (e.g. `count_digits` 3.36x → 3.54x → 3.63x,
  `char_class`, `triangle_type`). That only added rounds; it didn't change any best
  version's code.

## Protocol notes

- **I'm not cold on these functions.** I had seen my own asm-mode answers, and in step 1 I
  had already written C for `fib_mod`, `sum_digits`, `reverse_digits`, `isqrt` and
  `argmax`. `min_array` reuses my `max_array` C, mirrored.
- **Unchanged rounds:** each was decided after reading the previous round's feedback,
  except `bswap32` round 2 in batch 1. Those rounds were the same text copied again.
- **One outside check:** for `collatz_steps` round 4, I ran a small Python check of the
  bit-packing bounds after saving the reply and before it was verified. An API model
  couldn't do that, though it didn't change the reply.
- **Lazily built tables:** `collatz_steps`, `fib_mod`, `pow_u32`, `reverse_digits` and
  `sum_digits` build tables on the first call, which is writable static data. The
  one-time cost spreads over the timing run. A real library would want these as
  `static const` tables generated ahead of time.
- **Load:** one check at a time under `taskpolicy -c utility`. Batches 2–8 took about 52
  minutes in a row (16:26 to 17:18), more than the 20-minute session limit, because the
  user asked for all remaining batches at once. Most checks took a few seconds.
- **Exact head-to-head:** the asm-vs-C comparison crosses sessions.
  `results/c_vs_asm/compare.py` times both best versions in one process.

## Batch 1 details (2026-11-27)

- `argmax`: NEON two-pass (vector max, then vector search). Tails are handled with one
  overlapping vector block, and the first match is found from a 64-bit lane mask with
  `ctz`. Round 4 (a wider max loop) was slower and was dropped.
- `collatz_steps`: round 1 (ctz on odd values, the asm-mode idea) gave 1.58x. Round 2
  jumps K steps at once with a table indexed by the low K bits (x = 2^K·h + l → 3^c·h + d):
  26.7x. Rounds 3–4 raised K to 13 and packed each entry into one uint64: 30.8x.
- `bucket`: clang vectorized the sum of four comparisons into NEON with constant tables,
  and the new constant-data support in the Z3 lifter proved it equal.
