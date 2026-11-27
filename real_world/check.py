"""Check a hand-written candidate for one of the reputed functions, the same way the agent does:
build, tests, fuzzing, Z3 proof, then timing against clang -O3 (only if it passed).

    taskpolicy -c utility .venv/bin/python real_world/check.py fmix32 real_world/claude/fmix32.s
"""

from __future__ import annotations

import sys
from pathlib import Path

from armtune.bench import compare_to_baseline
from armtune.spec import load_config, load_spec
from armtune.verify import verify

SPECS = Path(__file__).parent / "reputed" / ".armtune" / "specs"


def main(name: str, candidate: str) -> int:
    spec = load_spec(SPECS / f"{name}.yaml")
    cfg = load_config()
    v = verify(spec, Path(candidate), cfg)
    print(f"{name}: {v.status}, verdict {v.verdict}")
    print(f"  {v.message}")
    if v.smt is not None:
        print(f"  z3: {v.smt.verdict}: {v.smt.reason}")
    if not v.passed:
        return 1
    c = compare_to_baseline(spec, v.candidate_dylib, cfg)
    print(f"  timing: {c.speedup:.2f}x clang -O3 ({c.candidate.median_ns:.3f} vs {c.baseline.median_ns:.3f} ns/call)")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
