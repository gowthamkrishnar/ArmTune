# ArmTune report: reputed

11 function(s) found, 11 ready, 1 proposed (proved equal by Z3 and faster than clang -O3).

| Function | Where | Result |
|---|---|---|
| `generic_fls` | linux_bits.c:6 | ready (not optimised in this run) |
| `generic___ffs` | linux_bits.c:20 | ready (not optimised in this run) |
| `__sw_hweight32` | linux_bits.c:33 | ready (not optimised in this run) |
| `fmix32` | murmur3.c:6 | ready (not optimised in this run) |
| `fmix64` | murmur3.c:15 | ready (not optimised in this run) |
| `musl_isdigit` | musl_ctype.c:3 | ready (not optimised in this run) |
| `musl_toupper` | musl_ctype.c:7 | ready (not optimised in this run) |
| `sqlite3VarintLen` | sqlite_varint.c:7 | **proposed: 3.47x, proved** (.armtune/out/sqlite3VarintLen.s) |
| `XXH32_round` | xxhash.c:12 | ready (not optimised in this run) |
| `XXH32_avalanche` | xxhash.c:19 | ready (not optimised in this run) |
| `XXH64_avalanche` | xxhash.c:28 | ready (not optimised in this run) |

## Using a proposal

1. Add `.armtune/out/<name>.s` to the build for Apple arm64.
2. Apply `.armtune/out/<name>.patch`, which compiles the C version out when `ARMTUNE_ASM` is defined, and add `-DARMTUNE_ASM` for that build.
3. Time it in your program, not only here. The speedup was measured on calls through a function pointer; if the compiler inlines the C into its callers, the inlined C can be faster than a call to the assembly.
