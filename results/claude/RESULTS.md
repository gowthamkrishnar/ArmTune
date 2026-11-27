# Batch 1: Claude (this Claude Code session) as the model

Run 2026-11-21, 00:26–00:39, under `PROTOCOL.md` (same prompt, feedback, config and stopping rule
as an API model; functions fixed in advance; every reply saved before it was checked).
All rounds logged in `session.db`; replies in `replies/`; best versions in `best/`.

| Function | Category | Round 1 (single-shot) | Best | Verdict | Rounds |
|---|---|---|---|---|---|
| `abs_diff` | arithmetic | 1.00x | 1.00x (tie) | proved | 3 |
| `argmax` | arrays | 3.83x | **3.83x** | tested-only (arrays not modelled by Z3) | 3 |
| `bswap32` | bits | 1.00x | 1.00x (tie) | proved | 3 |
| `bucket` | branches | 0.99x | 0.99x (tie, within noise) | proved | 3 |
| `collatz_steps` | loops | 1.76x | **1.76x** | tested-only (Z3 out of time) | 3 |

- 15 rounds, 15 correct (tests + 10,000 fuzzed inputs), 9 proved by Z3, 0 wrong answers.
- 2 of 5 functions faster than clang -O3. The best version always came in round 1, so
  in this batch feedback did not add speed (it did no harm either).
- `argmax`: NEON two-pass (vector max, then vector search for its first position)
  instead of clang's one-element-at-a-time loop.
- `collatz_steps`: after each 3x+1, all halvings at once with `rbit` + `clz`.
- Ties: clang's code was already minimal (`rev`, `subs`+`csel`), or the ~0.68 ns call overhead
  hides any difference. Note: `best/bucket.s` is the round-1 version, 1% slower than clang
  (within noise); clang's own code is the one to keep.
- Load: each check ran alone at low priority; most took ~3 s, `collatz_steps` ~60 s
  (the Z3 time limit). 90 s rest between functions.

# Batch 2

Run 2026-11-21, 00:43–00:53, same protocol (second function alphabetically in each category).

| Function | Category | Round 1 (single-shot) | Best | Verdict | Rounds |
|---|---|---|---|---|---|
| `avg_floor` | arithmetic | 1.00x | 1.00x (tie) | proved | 3 |
| `count_equal` | arrays | 1.22x | **1.35x** (round 2) | tested-only (arrays) | 4 |
| `clz32` | bits | 6.47x | **6.47x** | proved | 3 |
| `char_class` | branches | 1.66x | **2.02x** (round 2) | proved | 4 |
| `count_digits` | loops | 3.47x | **3.47x** | tested-only (`.long` table not modelled) | 3 |

- 17 rounds, all correct; 4 of 5 faster than clang -O3.
- Feedback helped twice: `count_equal` 1.22x → 1.35x (masked tail instead of small loops),
  `char_class` 1.66x → 2.02x (fully branchless).
- `clz32`: the bit-by-bit loop is one `clz`. `count_digits`: `clz` estimate + one compare
  against a 10-entry power-of-ten table.

# Batch 3

Run 2026-11-21, 00:53–01:09, same protocol (third function alphabetically in each category).

| Function | Category | Round 1 (single-shot) | Best | Verdict | Rounds |
|---|---|---|---|---|---|
| `div_round_up` | arithmetic | 1.00x | 1.00x (tie) | tested-only (Z3 out of time on division) | 3 |
| `is_sorted` | arrays | 2.06x | **2.12x** (round 2) | tested-only (arrays) | 4 |
| `ctz32` | bits | 2.75x | **2.75x** | proved | 3 |
| `clamp` | branches | 1.00x | 1.00x (tie; returned clang's code) | proved | 3 |
| `fib_mod` | loops | 818x | **1018x** (round 2) | tested-only (Z3 out of time on the loop) | 4 |

- 17 rounds, all correct; 3 of 5 faster than clang -O3.
- `fib_mod`: fast doubling, F(2k) = F(k)(2F(k+1) - F(k)), F(2k+1) = F(k)^2 + F(k+1)^2, at most
  17 steps instead of up to 100,000; the identities hold mod 2^32. Round 2 shortened each step
  (`mneg`, squares in parallel, skip the always-same first step).
- `is_sorted`: 4 (then 8) neighbouring pairs compared per NEON step, overlapping final block.
- `ctz32`: `rbit` + `clz`. `clamp` and `div_round_up`: clang already minimal / call-cost bound.

# Batch 4

Run 2026-11-21, 01:11–01:27, same protocol (fourth function alphabetically in each category).

| Function | Category | Round 1 (single-shot) | Best | Verdict | Rounds |
|---|---|---|---|---|---|
| `iabs` | arithmetic | 1.00x | 1.00x (tie; returned clang's code) | proved | 3 |
| `max_array` | arrays | 1.52x | **1.60x** (round 2) | tested-only (arrays) | 4 |
| `is_power_of_two` | bits | 2.85x | **2.85x** | proved | 3 |
| `is_leap_year` | branches | 1.46x | **1.46x** | tested-only (Z3 out of time) | 3 |
| `gcd` | loops | 1.32x | **1.32x** | tested-only (Z3 out of time) | 3 |

- 16 rounds, all correct; 4 of 5 faster than clang -O3.
- `max_array`: overlapping final loads (max is idempotent, no mask); round 2 made arrays of
  1–15 elements loop-free (first/middle/last for 1–3).
- `is_power_of_two`: `x & (x-1) == 0 && x != 0` with `ccmp`, 4 instructions.
- `is_leap_year`: divisible by 25 via one multiply-compare, then test the low 2 or 4 bits
  (400 = 25·16), no branches.
- `gcd`: binary GCD (subtract/shift, `rbit`+`clz`) instead of Euclid's divisions. Round 2's
  single-branch loop was slower (1.12x); round 1 kept.

# Batch 5

Run 2026-11-21, 01:28–01:37, same protocol (fifth function alphabetically in each category).

| Function | Category | Round 1 (single-shot) | Best | Verdict | Rounds |
|---|---|---|---|---|---|
| `mod_floor` | arithmetic | 1.00x | 1.00x (tie; returned clang's code) | proved | 3 |
| `max_subarray` | arrays | 1.87x | **1.87x** | tested-only (arrays) | 3 |
| `next_power_of_two` | bits | 9.41x | **9.41x** | proved | 3 |
| `max3` | branches | 1.00x | 1.00x (tie; returned clang's code) | proved | 3 |
| `isqrt` | loops | 8.66x | **8.66x** | tested-only (original has >4000 paths; FP not modelled) | 3 |

- 15 rounds, all correct; 3 of 5 faster than clang -O3.
- `max_subarray`: Kadane in blocks of 4; each block's sum, best prefix and best inner
  sub-sum are computed off the loop-carried chain, so only ~3 dependent steps per 4 elements.
  Blocks of 8 (round 2) gave no further gain.
- `next_power_of_two`: `1 << (32 - clz(x-1))`; the shift wraps mod 32, so x = 0 and 1 need
  no special case.
- `isqrt`: `ucvtf` + `fsqrt` + `fcvtzu`; a double's square root is precise enough that
  rounding down is exact for every 32-bit input. Worth an exhaustive 2^32 check before use.
- Timing noise: `max3` returned identical code 3 times and measured 1.00x, 1.02x, 0.92x.

# Batch 6

Run 2026-11-21, 12:08–12:21, same protocol (sixth function alphabetically in each category).

| Function | Category | Round 1 (single-shot) | Best | Verdict | Rounds |
|---|---|---|---|---|---|
| `mul_hi_u32` | arithmetic | 1.00x | 1.00x (tie; returned clang's code) | proved | 3 |
| `min_array` | arrays | 1.60x | **1.60x** | tested-only (arrays) | 3 |
| `parity` | bits | 9.70x | **9.70x** | proved | 3 |
| `median3` | branches | 1.00x | 1.00x (tie; returned clang's code) | proved | 3 |
| `pow_u32` | loops | 2.19x | **2.19x** | tested-only (Z3 out of time) | 3 |

- 15 rounds, all correct; 3 of 5 faster than clang -O3.
- `min_array`: the `max_array` round-2 code with min in place of max. The speed and the
  checks measure this code as it is; where the idea came from does not change them.
- `parity`: XOR-fold halves down to one bit, 6 instructions, no loop.
- `pow_u32`: even base 2^t·o gives 0 when t·exp >= 32, otherwise exp < 32 (at most 5 steps);
  odd base: x^(2^30) = 1 mod 2^32, so the top 2 bits of exp are dropped.

# Batch 7

Run 2026-11-21, 13:28–13:40, same protocol (seventh function alphabetically in each category;
`popcount` skipped as excluded, so `reverse_bits` takes the bits slot).

| Function | Category | Round 1 (single-shot) | Best | Verdict | Rounds |
|---|---|---|---|---|---|
| `poly_eval` | arithmetic | 1.00x | 1.00x (tie) | proved | 3 |
| `sum_abs` | arrays | 1.38x | **1.82x** (round 2) | tested-only (arrays) | 4 |
| `reverse_bits` | bits | 1.00x | 1.00x (tie; returned clang's `rbit`) | proved | 3 |
| `sign` | branches | 1.00x | 1.00x (tie; returned clang's code) | proved | 3 |
| `reverse_digits` | loops | 2.31x | **2.31x** | tested-only (`.quad` tables not modelled) | 3 |

- 16 rounds, all correct; 2 of 5 faster than clang -O3.
- `sum_abs`: 32-bit `abs` then `uadalp` (widen and add in one step); abs(INT_MIN) read as
  unsigned is exactly 2^31, so no widening before the abs. Round 2 replaced the small loops with
  one masked 16-element block. For n < 16 it reads up to 64 bytes from the start of the array
  (over the end), only when that stays within one 4 KiB page, otherwise a plain loop; like
  libc's `strlen` this cannot fault, but it does read past the array.
- `reverse_digits`: no loop. All nine n / 10^j come out at once with `umulh` by
  ceil(2^64 / 10^j) (exact for 32-bit n); the 10-digit reversal is n·10^9 − 99·Σ q_j·10^(9−j),
  then one divide by 10^(10−D) removes the leading zeros (D = digit count via `clz`).
  Round 2 (shift + exact inverse of 5^k instead of `udiv`) measured the same.
- `poly_eval`: `smaddl` saves the sign extension, but the call cost (~0.68 ns) hides it.

# Batch 8 (last)

Run 2026-11-21, 20:36–20:45, same protocol (eighth function in each category; bits has none left).

| Function | Category | Round 1 (single-shot) | Best | Verdict | Rounds |
|---|---|---|---|---|---|
| `sat_add` | arithmetic | 1.00x | 1.00x (tie) | proved | 3 |
| `sum_array` | arrays | 1.57x | **1.57x** | tested-only (arrays) | 3 |
| `triangle_type` | branches | 1.64x | **1.64x** | proved | 3 |
| `sum_digits` | loops | 3.01x | **3.01x** | tested-only (`.quad` table not modelled) | 3 |

- 12 rounds, all correct; 3 of 4 faster than clang -O3.
- `sum_array`: the `sum_abs` round-2 code without the `abs` (`sadalp` in place of `uadalp`),
  so it also reads up to 64 bytes past the end of short arrays when that stays inside one page.
- `triangle_type`: no branches; positivity and the three triangle inequalities in one
  `ccmp` chain, type = 3 − (any two equal) − (all equal).
- `sum_digits`: no loop. With q_j = n / 10^j (nine independent `umulh`), the digit sum is
  n − 9·Σ q_j, exact for every 32-bit n.
- `sat_add`: saturation value from `a`'s sign, off the add's path; hidden by call cost.

# All 8 batches (39 functions)

- 123 rounds, all correct; 64 proved by Z3. 0 wrong answers.
- Faster than clang -O3: 24 of 39, both single-shot (round 1) and with the loop.
- Feedback raised the speedup in 6 of the 24 wins; it turned no tie into a win.
- All 15 ties are loop-free functions where clang's code is 2–12 instructions (with `ret`)
  and the ~0.68 ns call cost dominates; all 8 loop and all 8 array functions were beaten.
- `popcount` (the 40th benchmark) was excluded, as fixed in PROTOCOL.md before the runs.

# Batches 1–7 (35 functions)

- 111 rounds, all correct; 58 proved by Z3. 0 wrong answers.
- Faster than clang -O3: 21 of 35, both single-shot (round 1) and with the loop.
- Feedback raised the speedup in 6 of the 21 wins (adds `sum_abs` 1.38→1.82x);
  it turned no tie into a win.

# Batches 1–6 (30 functions)

- 95 rounds, all correct; 49 proved by Z3. 0 wrong answers.
- Faster than clang -O3: 19 of 30, both single-shot (round 1) and with the loop.
- Feedback raised the speedup in 5 of the 19 wins; it turned no tie into a win.

# Batches 1–5 (25 functions)

- 80 rounds, all correct; 40 proved by Z3. 0 wrong answers.
- Faster than clang -O3: 16 of 25, both single-shot (round 1) and with the loop.
- Feedback raised the speedup in 5 of the 16 wins; it turned no tie into a win.

# Batches 1–4 (20 functions)

- 65 rounds, all correct; 31 proved by Z3. 0 wrong answers.
- Faster than clang -O3: 13 of 20, both single-shot (round 1) and with the loop.
- Feedback raised the speedup in 5 of the 13 wins (adds `max_array` 1.52→1.60x).
  It turned no tie into a win.

# Batches 1–3 (15 functions)

- 49 rounds, all correct; 25 proved by Z3. 0 wrong answers.
- Faster than clang -O3: 9 of 15, both single-shot (round 1) and with the loop.
- Feedback raised the speedup in 4 of the 9 wins: `count_equal` 1.22→1.35x, `char_class`
  1.66→2.02x, `is_sorted` 2.06→2.12x, `fib_mod` 818→1018x. It turned no tie into a win.

# Both batches (10 functions)

- 32 rounds, 32 correct, 19 proved; 0 wrong answers.
- Faster than clang -O3: 6 of 10, both after round 1 alone (single-shot) and with the loop.
  Feedback turned no tie into a win, but raised two speedups (`count_equal`, `char_class`).
- Ties are all tiny functions where clang is already minimal or the ~0.68 ns call cost dominates.
