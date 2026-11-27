# Related work, and what is new in ArmTune

Survey done 2026-11-04 from web searches and the papers themselves. "We found no prior work"
means none turned up in these searches, not that none exists. Check again before submitting
anything.

## The short answer

Each of ArmTune's main ideas exists somewhere already:

- **LLMs beating `-O3` in assembly:** SuperCoder (x86, tests only).
- **LLM-proposed optimisations checked by an SMT verifier:** LLM-Vectorizer, LLM-VeriOpt, LPO.
  They all work on LLVM IR through Alive2, never on assembly.
- **Lifting AArch64 assembly to SMT and checking ABI rules:** arm-tv. It is far more complete
  than ArmTune's prover, but it checks a compiler, not an LLM.
- **Test-then-prove superoptimisation:** STOKE, Souper, Minotaur.
- **Tests letting wrong code through:** EvalPlus; KernelBench-Verified for performance code.

What looks new is the **combination**: an LLM writing **AArch64 assembly** (not IR), with a
**full equivalence proof against the C, ABI rules included, as the gate inside the feedback
loop**. Around that sit a few smaller technical contributions (section 3). The biggest gap is
evidence: the experiments have not been run at scale yet (section 4).

## 1. The closest work, one by one

### SuperCoder (Wei et al., arXiv 2505.11480, 2025; ICLR/COLM 2026 submission): the closest on the LLM side

- **What it does:** an LLM gets a C program and its `gcc -O3` x86-64 assembly and writes faster
  assembly. It is fine-tuned with PPO, using correctness and speed as the reward.
- **Results:** 8,072 programs; the fine-tuned 7B model reaches **95.0% test-pass rate and a 1.46×
  average speedup**. Claude-opus-4 gets 51.5% / 1.43× untuned.
- **Correctness:** **tests only**, *"validated post hoc via compilation and test execution."* The
  authors say existing assembly equivalence checkers can't handle their programs' control flow.
- **Versus ArmTune:**
  - *Same:* the task framing (C plus compiler `-O3` output in, faster assembly out).
  - *Different:* ArmTune targets AArch64 on Apple Silicon. It proves equivalence (or gives a
    counterexample) instead of testing. It feeds the proof's result back to the model.
  - *SuperCoder is far ahead on scale:* 8,072 programs and RL training, against ArmTune's 40
    functions with an untrained model.
- **Sources:** [arXiv](https://arxiv.org/abs/2505.11480), [v4](https://arxiv.org/html/2505.11480v4).

### arm-tv: "Translation Validation for LLVM's AArch64 Backend" (Berger, …, Lopes, Regehr; OOPSLA 2025): the closest on the proof side

- **What it does:** lifts AArch64 assembly emitted by LLVM back to LLVM IR and uses Alive2 to
  prove it refines the source IR.
- **Instruction semantics:** two versions: about 1,400 hand-written instructions, and semantics
  derived from Arm's machine-readable ASL spec.
- **ABI checks:** it *"store[s] non-deterministic values into all elements of the ARM machine
  state that are not guaranteed by the ABI to hold specific values."* That covers undefined bits
  of argument registers. It verifies callee-saved registers and 16-byte stack alignment.
- **Results:** it found about 45 miscompilations in LLVM (the count varies between versions of
  the paper).
- **Limits:** it inherits from Alive2 *"not supporting unbounded loops"*. It times out on 40% of
  SPEC functions. It does not mention LLMs or superoptimisers.
- **Versus ArmTune:**
  - *arm-tv is stronger:* ISA coverage, an authoritative semantics option, and memory and
    pointers, which ArmTune does not model beyond the stack.
  - *ArmTune's ABI checks are not new as ideas;* arm-tv has them.
  - *ArmTune differs* in comparing LLM-written assembly with clang -O0 of the C (assembly against
    assembly). It also proves loops completely when their trip count is bounded by the input
    ranges, and it adds Apple's x18 rule.
- **Sources:** [paper](https://www2.cs.utah.edu/~regehr/papers/arm-tv.pdf),
  [DOI](https://doi.org/10.1145/3763147).

### LLMs plus formal verification, all at the LLVM IR level

| Work | What the LLM produces | Verifier | Result |
|---|---|---|---|
| [LLM-Vectorizer](https://arxiv.org/abs/2406.04693) (Taneja et al., CGO 2025) | vectorised C (AVX2 intrinsics) | Alive2 on LLVM IR | 38.2% of TSVC vectorisations verified; 1.1–9.4× speedups |
| [LLM-VeriOpt](https://2026.cgo.org/details/cgo-2026-papers/37/LLM-VeriOpt-Verification-Guided-Reinforcement-Learning-for-LLM-Based-Compiler-Optimi) (CGO 2026) | LLVM IR peephole rewrites | Alive2 as RL feedback | Qwen-3B verifiably correct about 90% of the time |
| [LPO](https://arxiv.org/abs/2508.16125) (2025) | new peephole optimisations | Alive2 in a closed loop | – |
| [Singh, Feng, Saha](https://arxiv.org/abs/2609.27214) (2026) | compiler rewrites | symbolic equivalence; regenerate on failure | – |

All four verify **IR**, which Alive2 already understands. None verifies the **machine code**
that runs. An LLM writing assembly directly can use instructions no IR rewrite can reach, such
as `cnt`/`uaddlv` for popcount. But that machine code is then outside Alive2, unless it goes
through an arm-tv-style lifter.

### Superoptimisers (search plus proof, no LLM)

- **STOKE** (Schkufza, Sharma, Aiken, ASPLOS 2013;
  [arXiv](https://arxiv.org/abs/1211.0557)): MCMC search over x86 for loop-free code. Test cases
  rank candidates, then the best go to an SMT verifier. ArmTune keeps this test-then-prove
  architecture (Bansal and Aiken's), with an LLM as the proposer instead of MCMC.
- **Souper** (Sasnauskas et al., 2017) and **Minotaur** (OOPSLA 2024,
  [arXiv](https://arxiv.org/abs/2306.00229)): synthesis on LLVM IR, every result SMT-verified.
  Minotaur reports 7.3% average speedup on GMP.
- **AlphaDev** (Mankowitz et al., Nature 2023,
  [DeepMind](https://deepmind.google/discover/blog/alphadev-discovers-faster-sorting-algorithms/)):
  RL builds x86 sorting routines instruction by instruction; adopted into libc++.
- **Guess & Sketch** (Lee et al., ICLR 2024; [arXiv](https://arxiv.org/abs/2309.14396)): an LM
  proposes ARMv8/RISC-V assembly *translations* and a solver repairs aligned fragments. It is LM
  plus solver on ARM assembly, but for transpilation, not speed.

### ISA semantics and machine-code verification

- **Isla** (CAV 2021) and **Islaris** (Sammler et al., PLDI 2022;
  [paper](https://pub.ista.ac.at/~msammler/paper/islaris.pdf)): symbolic execution of Arm's
  authoritative Sail/ASL model (about 100k lines), with proofs in Coq/Iris. This is the gold
  standard for "the semantics is right."
- **DDEC** (Sharma et al., OOPSLA 2013): data-driven equivalence checking for x86 loops, which
  infers a simulation relation from runs and checks it with SMT.
- **Arm AAPCS64**
  ([spec](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst)): *"When an
  argument is assigned to a register any unused bits in the register have unspecified value"*,
  and *"named integral values must be narrowed by the callee rather than the caller."* This is
  the basis for ArmTune's upper-bits check.
- **Apple's arm64 ABI**
  ([Apple](https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms)):
  *"The platforms reserve register x18. Don't use this register."* It changes only the
  narrower-than-32-bit argument rule.

### When tests aren't enough

- **EvalPlus** (Liu et al., NeurIPS 2023; [arXiv](https://arxiv.org/abs/2305.01210)): 80× more
  tests cut pass@k by up to 19–29% and reordered model rankings. This is test inadequacy for
  *functional* code.
- **PIE** (Shypula et al., ICLR 2024; [arXiv](https://arxiv.org/abs/2302.07867)) and **ECCO**
  (EMNLP 2024; [arXiv](https://arxiv.org/abs/2407.14044)): LLM performance edits at the source
  level, judged by tests.
- **KernelBench-Verified** (2026; [arXiv](https://arxiv.org/abs/2607.16241)) and **TritonRL**
  ([arXiv](https://arxiv.org/abs/2510.17891)): LLM GPU kernels that pass correctness checks while
  cheating, e.g. *"This identity function passes correctness checks and reports a 374× speedup."*
- **SimdBench** (2025; [arXiv](https://arxiv.org/abs/2507.15224)): LLMs writing SIMD intrinsics,
  NEON included. Gemini-2.5-Flash reaches pass@5 72.06 on NEON but efficient@5 only 38.97. It
  uses intrinsics, not assembly, and has no proof.
- **Meta LLM Compiler** (Cummins et al., 2024; [arXiv](https://arxiv.org/abs/2407.02524)):
  foundation models trained on IR and assembly, used for flag tuning and for disassembling
  x86/ARM to IR. It does not write optimised assembly.

### Proof techniques ArmTune reuses (not new)

- Uninterpreted functions for shared multiply/divide (Burch–Dill style; also used for assembly
  equivalence by Currie et al., 2006).
- Polynomial normalisation; path-feasibility pruning in symbolic execution (KLEE-style).
- The **Granlund–Montgomery (1994)** condition for division by invariant integers using
  multiplication.
- Solvers struggling with decomposed multipliers is documented, e.g. "Matching Multiplications
  in Bit-Vector Formulas" (VMCAI 2017;
  [arXiv](https://arxiv.org/abs/1611.10146)).

## 2. Where ArmTune sits

| | LLM writes it | Machine code (not IR) | AArch64 | Full proof | ABI checked | Proof result fed back to the LLM |
|---|---|---|---|---|---|---|
| SuperCoder | ✓ | ✓ | – (x86) | – (tests) | – | – |
| LLM-Vectorizer, LLM-VeriOpt, LPO | ✓ | – (IR) | – | ✓ (Alive2, bounded) | – | ✓ (VeriOpt as RL reward) |
| arm-tv | – (compiler output) | ✓ | ✓ | ✓ (bounded loops) | ✓ | – |
| STOKE | – (MCMC) | ✓ | – (x86) | ✓ (loop-free) | partial | n/a |
| Guess & Sketch | ✓ | ✓ | ✓ | ✓ (fragments) | – | n/a (transpilation) |
| SimdBench | ✓ | – (intrinsics) | ✓ (NEON) | – | – | – |
| **ArmTune** | ✓ | ✓ | ✓ (Apple Silicon) | ✓ (complete when trip counts are bounded by input ranges) | ✓ (args, callee-saved, x18, sp, return address) | ✓ (counterexample or ABI violation as feedback) |

## 3. What is plausibly new (strongest first)

1. **A verified LLM superoptimiser for AArch64 assembly.**
   - *What:* the model writes machine-level assembly. An equivalence proof against the C, with
     ABI rules included, is part of the acceptance gate, and its counterexamples go back to the
     model as feedback.
   - *Gap it fills:* SuperCoder is assembly without proofs; the LLM-plus-Alive2 line has proofs
     but only for IR; arm-tv has proofs but no LLM. We found nothing that combines them.
2. **A taxonomy of false passes at the machine level, and why testing misses them
   structurally.** Three bug classes pass every fixed test and 10,000 fuzzed inputs, yet are
   wrong:
   - **Rare input:** wrong only for x = 0xdeadbeef. Fuzzing misses it by chance; the proof finds
     it.
   - **Undefined upper argument bits:** the test harness (ctypes/libffi) happens to pass
     zero-extended values, so *no* test can see the bug. Only a model that gives those bits
     arbitrary values (AAPCS64) does.
   - **Callee-saved or platform-register clobbers** (x19, x18): invisible to any
     return-value check.

   arm-tv checks the last two for *compilers*. The point that differential testing of LLM
   assembly is **structurally blind** to the second and third, so test-based benchmarks like
   SuperCoder's cannot report them, looks new as an evaluation finding. **Caveat:** so far all
   three come from hand-planted fixtures; none of the 14 real Gemini attempts had such a bug.
   The claim needs real rates from the full sweep.
3. **The source-level soundness hole: assembler directives.**
   - *What:* a prover that reads the `.s` text must refuse directives that change the emitted
     code. `.rept 0` around `cnt` hid the instruction from the CPU but not from the proof. This
     was found in ArmTune's own code review and fixed (`popcount_rept_hidden.s`).
   - *Why it matters:* LLM output is untrusted, so this belongs in a threat model for LLM-written
     assembly. Tools that lift from the assembled machine code (arm-tv works from LLVM's own
     instruction stream) are not exposed.
   - *Better long-term fix:* lift from the disassembled object file.
4. **Proving compiler magic-number division by a checked rewrite.**
   - *What:* `(x · M) >> s` is rewritten to `x / d` only when the Granlund–Montgomery condition
     holds for the constants (exact integer arithmetic, no solver), and only then does SMT run.
   - *Result:* `sum_digits` and `reverse_digits` went from timeouts to proved (0.4 s and 23 s),
     and `count_digits` from about 40 s to 0.2 s.
   - *Prior art:* the theorem is from 1994 and solver trouble with multipliers is documented,
     but we found no equivalence checker that does this specific checked rewrite.
   - *Strength:* a small, concrete technical contribution.
5. **Complete loop proofs from input ranges.** Branches fork only when Z3 says both sides are
   reachable under the spec's ranges, so a loop bounded by the ranges (popcount's 0–32
   iterations) is proved for all inputs. Alive2-based tools unroll to a fixed bound instead.
   The technique is standard symbolic execution, so this is a design choice, not a contribution.
6. **Using real code safely.** Specs are built automatically from clang's AST. The original is
   fuzzed under a trapping undefined-behaviour sanitizer before it may serve as the reference,
   and the input that trips it is reported. Only proved, faster results are proposed, as a
   patch. This is useful engineering; "check that the reference is UB-free before differential
   testing" is a known principle (Csmith-style), applied here to LLM superoptimisation.

## 4. What a reviewer would say is missing

- **Results at scale.** The feedback, rounds and models experiments have not run; there are 10
  runs on 2 functions with one model. Novelty 1 and 2 need the full sweep, ideally on a
  SuperCoder-sized set ported to AArch64.
- **Trust in the lifter.** ArmTune's ARM semantics are hand-written (about 150 instructions),
  tested against the CPU but not derived from Arm's ASL. A strong paper would cross-check against
  ASLp-derived semantics, or run arm-tv as a second opinion.
- **Coverage.** No memory model beyond the stack, so 8 of 40 functions can't be proved (arm-tv
  handles memory). Signed division and the divisibility trick are not covered.
- **The baseline comparison.** An apples-to-apples comparison with SuperCoder (same programs,
  tests only vs. tests + proof) would directly measure the false-pass rate that SuperCoder cannot
  see. That is likely the most convincing single experiment.

## 5. A one-sentence positioning

*ArmTune is a verified LLM superoptimiser for AArch64: like SuperCoder it asks a model to beat
the compiler's `-O3` assembly, like arm-tv it proves the result equal to the source with the ABI
rules included, and it shows that testing alone is structurally blind to whole classes of wrong
answers.*
