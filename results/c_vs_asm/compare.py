"""Step 1 of the pivot: does the same trick written in plain C, compiled by clang -O3,
match the hand-written assembly?

    python results/c_vs_asm/compare.py FN

For FN it compiles c/FN.c with clang -O3, runs ArmTune's full verify on the result
(fixed tests, fuzzing, Z3 on the compiled assembly), then times three libraries in the
same harness runs: clang -O3 on the original C, the C rewrite, and the best assembly
from results/claude/best/. One line of JSON per function is appended to results.jsonl.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from armtune.bench import baseline_dylib, time_dylibs
from armtune.build import BUILD_DIR, build_dylib, compile_to_asm
from armtune.spec import load_config, load_spec
from armtune.verify import verify

HERE = Path(__file__).resolve().parent
ASM_BEST = HERE.parent / "claude" / "best"


def main(fn: str) -> None:
    spec, cfg = load_spec(fn), load_config()
    out = BUILD_DIR / "c_vs_asm"
    out.mkdir(parents=True, exist_ok=True)

    c_asm = compile_to_asm(HERE / "c" / f"{fn}.c", "O3", out / f"{fn}.c.O3.s", cfg.clang)
    v = verify(spec, c_asm, cfg)
    print(f"{fn}: C rewrite verify: {v.verdict} ({v})")
    if not v.passed:
        sys.exit(1)

    libs = [baseline_dylib(spec, "O3", cfg),
            build_dylib(c_asm, clang=cfg.clang),
            build_dylib(ASM_BEST / f"{fn}.s", clang=cfg.clang)]
    base, c_t, asm_t = time_dylibs(spec, libs, cfg)
    row = dict(function=fn, verdict=v.verdict,
               clang_ns=base.median_ns, c_rewrite_ns=c_t.median_ns, asm_ns=asm_t.median_ns,
               c_speedup=base.median_ns / c_t.median_ns,
               asm_speedup=base.median_ns / asm_t.median_ns,
               asm_over_c=c_t.median_ns / asm_t.median_ns)
    print(json.dumps(row))
    with open(HERE / "results.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main(sys.argv[1])
