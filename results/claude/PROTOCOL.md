# Session-model protocol (Claude in Claude Code as the LLM)

Written 2026-11-21, before any of the functions below were looked at.

Goal: run the agent loop with the Claude Code session itself as the model, no API key,
under the same conditions an API model gets, so the results can be compared.

## Same inputs as an API model
- The model sees only what `armtune/agent.py` would send: `SYSTEM_PROMPT` and
  `initial_prompt(spec, clang -O3 asm)` from `armtune/llm.py`, then the feedback text from
  `agent._feedback` / `agent._timing_feedback`. `session_driver.py` prints exactly these.
- For a function under test the model does not open its `.c`, spec, baselines, `results/best/`,
  earlier runs or logs, other than through the driver.

## Same rules as an API model
- Config: `configs/default.yaml` unchanged (max 5 rounds, patience 2, min_gain 2%,
  10,000 fuzzed inputs, Z3 proof up to 60 s, 3 timing runs).
- One reply per round, saved to `replies/<fn>_r<k>.md` *before* it is checked.
  The driver refuses to re-check a round, and records a hash of every reply.
- The assembly is taken from the reply by the project's own `extract_asm`.
- Stopping rule identical to `agent._loop`; round 1 doubles as the single-shot result.

## Function choice (fixed in advance, no cherry-picking)
The alphabetically first function in each category:
`abs_diff` (arithmetic), `argmax` (arrays), `bswap32` (bits), `bucket` (branches),
`collatz_steps` (loops). `popcount` would be excluded anyway: its earlier result is in the README.

Later batches take the next function alphabetically in each category (batch k = k-th in each):
batch 2 is `avg_floor`, `count_equal`, `clz32`, `char_class`, `count_digits`;
batch 3 is `div_round_up`, `is_sorted`, `ctz32`, `clamp`, `fib_mod`;
batch 4 is `iabs`, `max_array`, `is_power_of_two`, `is_leap_year`, `gcd`;
batch 5 is `mod_floor`, `max_subarray`, `next_power_of_two`, `max3`, `isqrt`;
batch 6 is `mul_hi_u32`, `min_array`, `parity`, `median3`, `pow_u32`.
batch 7 is `poly_eval`, `sum_abs`, `reverse_bits`, `sign`, `reverse_digits`
(`popcount`, the 7th in bits, is skipped as excluded above, so `reverse_bits` moves up;
bits has no 8th function, so batch 8 has four).
batch 8 (last) is `sat_add`, `sum_array`, `triangle_type`, `sum_digits`.

## Logging
Every round is logged with the project's own `Store` to `results/claude/session.db`
(model `claude-opus-5-5-session`, experiment `session/loop`), kept apart from
`results/armtune.db`. Best verified versions go to `results/claude/best/`.

## Load on the Mac
One check at a time under `taskpolicy -c utility` (low priority, efficiency cores),
about 90 s rest between functions, stop at 20 minutes of wall-clock time; unfinished
functions resume from `state/`.

## Known limits
- The model is not "cold": it knows the project and its earlier results on other functions.
  This does not affect the speed or correctness numbers, which measure the submitted assembly
  itself; it only matters when comparing models on how they solve unseen problems.
- No token counts or cost (there are no API calls).
