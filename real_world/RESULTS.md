# ArmTune on reputed functions: first results

11 integer functions from well-known projects (MurmurHash3, xxHash, the Linux kernel,
musl libc, SQLite) in `real_world/reputed/`, run with `armtune optimize`, at most 3 rounds each.
Model: Gemini 3.6 Flash (free API tier: 20 requests a day per model, so the run was split over two keys).
Each round is checked by tests, 10,000 fuzzed inputs and a Z3 proof, then timed against clang -O3.

| Function | From | Best speedup vs clang -O3 | Verdict | Notes |
|---|---|---|---|---|
| `fmix32` | MurmurHash3 | 1.00x | proved | tie: clang's code is already optimal |
| `fmix64` | MurmurHash3 | 1.01x | tested-only | Z3 timed out on two chained 64-bit multiplies |
| `XXH32_round` | xxHash | 1.00x | proved | tie |
| `XXH32_avalanche` | xxHash | 1.00x | proved | tie |
| `XXH64_avalanche` | xxHash | 1.00x | proved | tie |
| `generic_fls` | Linux kernel | **1.78x** | **proved** | 5 branches replaced by one `clz`; proposal in `reputed/.armtune/out/` |
| `generic___ffs` | Linux kernel | **1.71x** | **proved** | 6 branches replaced by `rbit` + `clz` |
| `__sw_hweight32` | Linux kernel | 1.00x | proved | tie: clang already turns this into `cnt` |
| `musl_isdigit` | musl libc | 1.00x | proved | tie: 2 instructions to begin with |
| `musl_toupper` | musl libc | 1.00x | proved | tie |
| `sqlite3VarintLen` | SQLite | **3.47x** | **proved** | the loop replaced by `clz` and a multiply |

31 rounds, all 31 correct (no wrong answer from the model), 26 proved for every input.
3 of 11 functions are proved and faster; proposals (`.s` + patch) are in `reputed/.armtune/out/`.

## What it shows

- Straight-line multiply/shift/xor code (the hash finalisers) is already compiled optimally
  by clang; the model matches it but cannot beat it. That is an honest negative result.
- Code written as a portable pattern of branches or a loop (`generic_fls`, `generic___ffs`,
  `sqlite3VarintLen`) is where the model wins: it recognises what the code computes and uses
  the chip's instruction for it (`clz`, `rbit`). Clang did not recognise these patterns.
- The wins are exactly the cases where the proof matters most: the new code looks nothing
  like the original, so only a proof over every input makes it safe to use.

## The three proposed changes

**SQLite `sqlite3VarintLen`, 3.47x.** The C loops, shifting by 7 bits until the value is
gone. The model computes the answer directly: with b = clz(v | 1), the byte count is
(2590 - 37·b) >> 8, a multiply-shift that equals ceil((64 - b) / 7) for every b. Z3 proved it
for all 2^64 inputs.

```asm
_sqlite3VarintLen:
	orr	x0, x0, #1
	clz	x0, x0
	mov	w1, #37
	mov	w2, #2590
	msub	w0, w0, w1, w2
	lsr	w0, w0, #8
	ret
```

**Linux `generic___ffs`, 1.71x.** Six halving tests become "reverse the bits, count leading
zeros". For word = 0 the C returns 63; `64 - (64 >> 6)` = 63 keeps even that case identical.

```asm
_generic___ffs:
	rbit	x0, x0
	clz	x0, x0
	sub	x0, x0, x0, lsr #6
	ret
```

**Linux `generic_fls`, 1.78x.**

```asm
_generic_fls:
	mov	w1, #32
	clz	w8, w0          ; leading zero bits (32 for x == 0)
	sub	w0, w1, w8      ; 32 - clz = 1-based index of the top set bit; 0 for x == 0
	ret
```

## The hashfile app

`real_world/hashfile/` (MurmurHash3 over every line of a file) was built for an end-to-end
test, but its only replaceable hot function, `fmix32`, tied clang, so there is no speedup to
measure end to end yet.

## Running it again

    zsh real_world/run_sets.sh

With a paid key (billing enabled in AI Studio) Pro models also become available.

## Claude (by hand) vs Gemini 3.6 Flash

The same 11 functions, with Claude (Opus 5.5, this Claude Code session) writing the assembly
instead of an API model: one attempt each, checked by `real_world/check.py` (the same tests,
10,000 fuzzed inputs, Z3 proof and timing as the agent loop). Candidates are in `real_world/claude/`.

| Function | Gemini best | Gemini verdict | Claude | Claude verdict |
|---|---|---|---|---|
| `fmix32` | 1.00x | proved | 1.00x | proved |
| `fmix64` | 1.01x | tested-only | 1.00x | **proved** |
| `XXH32_round` | 1.00x | proved | 1.00x | proved |
| `XXH32_avalanche` | 1.00x | proved | 1.00x | proved |
| `XXH64_avalanche` | 1.00x | proved | 1.00x | proved |
| `generic_fls` | 1.78x | proved | 1.77x | proved |
| `generic___ffs` | 1.71x | proved | 1.71x | proved |
| `__sw_hweight32` | 1.00x | proved | 1.00x | proved |
| `musl_isdigit` | 1.00x | proved | 1.00x | proved |
| `musl_toupper` | 1.00x | proved | 1.00x | proved |
| `sqlite3VarintLen` | 3.47x | proved | 3.45x | proved |

11 of 11 proved on the first attempt (Gemini: 26 of 31 rounds proved, over up to 3 rounds each).
Throughput speedups are the same within timing noise; latency (below) separates them.

## Latency: chained calls

The table above is throughput: independent calls that the core overlaps, so every short
function hits the same floor of about 0.70 ns per call and differences in dependency-chain
length cannot show. `armtune bench --latency` (added for this) makes each call's input depend on
the previous call's result, so calls run one after another and the chain length is what is
timed. Measured with `real_world/latency.py`: clang -O3, Gemini's best verified round and
Claude's version, timed round-robin in the same process (median of 3 processes).

| Function | clang -O3 ns | Gemini ns | Claude ns | Gemini | Claude |
|---|---|---|---|---|---|
| `fmix32` | 3.361 | 3.361 | 3.364 | 1.00x | 1.00x |
| `fmix64` | 3.366 | 3.363 | 3.369 | 1.00x | 1.00x |
| `XXH32_round` | 1.803 | 1.804 | 1.804 | 1.00x | 1.00x |
| `XXH32_avalanche` | 3.361 | 3.365 | 3.364 | 1.00x | 1.00x |
| `XXH64_avalanche` | 3.366 | 3.362 | 3.368 | 1.00x | 1.00x |
| `generic_fls` | 3.560 | 1.353 | 1.353 | 2.63x | 2.63x |
| `generic___ffs` | 3.628 | 1.576 | 1.353 | 2.30x | **2.68x** |
| `__sw_hweight32` | 3.922 | 4.167 | 3.921 | **0.94x** | 1.00x |
| `musl_isdigit` | 1.579 | 1.580 | 1.578 | 1.00x | 1.00x |
| `musl_toupper` | 1.579 | 1.579 | 1.579 | 1.00x | 1.00x |
| `sqlite3VarintLen` | 2.510 | 2.469 | 2.024 | 1.02x | **1.24x** |

What latency shows that throughput hid:

- **SQLite: Claude 1.24x, Gemini 1.02x.** Both looked like 3.45x in throughput. When each call
  waits for the last, Gemini's `orr` + 3-cycle `msub` chain is barely shorter than clang's loop;
  Claude's `clz`, `add`, `sub`, `lsr` chain is about 20% faster than both.

```asm
; Claude: no orr, no multiply. (640 - 9*clz(v)) >> 6 equals ceil(bits/7) for clz = 0..64,
; including v == 0 (clz = 64 -> 1).
_sqlite3VarintLen:
	clz	x8, x0
	mov	w9, #640
	add	w8, w8, w8, lsl #3
	sub	w8, w9, w8
	lsr	w0, w8, #6
	ret
```

- **Linux `__ffs`: Claude 2.68x, Gemini 2.30x.** Gemini ends with `sub x0, x0, x0, lsr #6`, a
  shifted-operand subtract that costs an extra cycle on Apple cores. Claude sets bit 63 first
  (`orr`), so `rbit` + `clz` already give 63 for a zero word and no fix-up is needed.
- **`__sw_hweight32`: Gemini 0.94x, slower than clang.** It tied in throughput; chained, its
  version loses 6%. Claude's matches clang.
- **Hash finalisers and musl:** still exact ties. They are already a minimal chain.
- **The NEON popcount trick costs latency.** In the benchmark suite, `popcount` is 9.6x faster
  in throughput but about 1.6x in latency: moving a value to the vector unit and back takes
  several cycles each way. Which number matters depends on how the caller uses the function.

Other Claude-specific tricks (equal speed here): `musl_isdigit` uses the borrow of a 64-bit
subtract; `musl_toupper` replaces `& 0x5f` with `- 32` (equal for 'a'..'z'), so no constant is
built.
