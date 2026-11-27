# Step 1: same trick in plain C vs hand-written assembly

Run 2026-11-25 with `compare.py`, one function at a time under `taskpolicy -c utility`,
90 s rests. For each function: the C rewrite in `c/` compiled with clang -O3, passed
ArmTune's full verify (fixed tests + 10,000 fuzzed inputs; Z3 could not decide any of the
five, see below), then all three libraries were timed together in the same harness runs.

| Function | Trick | clang -O3 on original | C rewrite (clang -O3) | Hand assembly | Assembly vs C |
|---|---|---|---|---|---|
| `sum_digits` | n − 9·Σ n/10^j | 1.00x | **3.36x** | 3.02x | C 10% faster |
| `isqrt` | `sqrt` on a double | 1.00x | **8.66x** | **8.66x** | identical code |
| `reverse_digits` | parallel digit formula | 1.00x | 1.93x | **2.12x** | asm 10% faster (≈ noise) |
| `fib_mod` | fast doubling | 1.00x | 759x | **1010x** | asm 33% faster |
| `argmax` | two passes (max, then find) | 1.00x | 2.71x | **3.82x** | asm 41% faster |

## What it shows
- The algorithm is nearly all of the gain. In every case the plain-C rewrite alone gets
  most of the speed-up (759x of 1010x, 2.7x of 3.8x, and all of it for `isqrt` and `sum_digits`).
- Hand assembly adds 0–40% on top in 3 of 5, and loses in 1:
  - `fib_mod`: the extra 33% comes from instruction-level tweaks made in round 2
    (`mneg`, skipping the always-same first step); round 1's assembly measured 818x, close to C.
  - `argmax`: clang vectorises the max pass but not the "find first index" pass; the assembly
    does both with NEON. NEON intrinsics in C would likely close this, untested.
- Conclusion: the pivot holds. Generate C first; keep assembly (or intrinsics) as an optional
  polish step for hot array loops, where it can still add up to ~1.4x.

## Gap found for step 2
None of the five C rewrites could be proved by Z3: clang put constants in
`__TEXT,__literal16`, which the proof parser rejects, and the originals of `fib_mod` and
`isqrt` are too long for Z3 anyway. A C mode needs the parser to accept clang's
read-only constant sections, or most C rewrites will end up "tested-only".
