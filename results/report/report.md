# ArmTune results

Generated from `armtune.db`: 5 completed run(s). Regenerate with `armtune report`.

**With feedback, the agent produced correct, faster code for 100% of functions vs 100% single-shot (1 function), and stronger verification caught 0% of outputs that passed tests but were wrong.**

## 1. Does feedback help?

![feedback](1_feedback.png)

| arm | runs | correct | correct and faster |
|---|---|---|---|
| single_shot | 1 | 100% | 100% |
| loop | 1 | 100% | 100% |

Compared on the functions every arm finished; left out (some arm has no finished run): clamp.

## 2. How many rounds are worth it?

No `rounds` runs yet: `python experiments/run_all.py --only rounds`.

## 3. Are tests enough?

![checks](3_checks.png)

| accepted by | accepted | known wrong | false-pass rate |
|---|---|---|---|
| fixed tests only | 11 | 0 | 0% |
| tests + fuzzing | 11 | 0 | 0% |
| tests + fuzzing + SMT | 11 | not measurable (nothing checks after it) | – |

Of the 11 outputs that passed the fixed tests: 0 failed fuzzing, 0 passed fuzzing but failed the Z3 proof, 11 were proved equal and 0 are tested only (no proof either way).

## 4. Where does the agent win?

![categories](4_categories.png)

| category | faster | tie | slower | no correct version |
|---|---|---|---|---|
| bits | 1 | 0 | 0 | 0 |

## 5. Which model, at what cost?

No `models` runs yet: `python experiments/run_all.py --only models`.

## Best wins over clang -O3

- [popcount](../examples/1_popcount.md)
