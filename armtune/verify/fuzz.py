"""Random input comparison, original vs candidate.

Inputs start with edge values (0, -1, INT_MIN, INT_MAX, range bounds, empty arrays)
and their combinations, then random values biased toward small numbers and powers
of two. Every input stays inside the spec's declared ranges, since the original is
only a valid reference there.
"""

from __future__ import annotations

import itertools
import random
from pathlib import Path

from armtune.runner import IsolatedFunction, NativeFunction, reference_function, run_isolated
from armtune.spec import INT_BOUNDS, Arg, FunctionSpec
from armtune.verify import CheckResult, Counterexample
from armtune.verify.tests import compare

INTERESTING = [0, 1, -1, 2, -2, 7, 255, 256, 2**15, 2**16, 2**31 - 1, -(2**31), 2**31, 2**32 - 1,
               2**63 - 1, -(2**63), 2**64 - 1]


def _bounds(arg: Arg) -> tuple[int, int]:
    if arg.type == "int32_array":
        return arg.elem_range
    return arg.range or INT_BOUNDS[arg.type]


def edge_values(lo: int, hi: int) -> list[int]:
    """Edge values in [lo, hi], most important first: 0, the bounds, then +-1 and the rest."""
    rest = sorted(set(INTERESTING + [lo + 1, hi - 1]), key=lambda v: (abs(v), v))
    out = []
    for v in [0, lo, hi, -1, 1, *rest]:
        if lo <= v <= hi and v not in out:
            out.append(v)
    return out


def _random_int(rng: random.Random, lo: int, hi: int) -> int:
    r = rng.random()
    if r < 0.2:
        return rng.choice(edge_values(lo, hi))
    if r < 0.4:
        v = rng.randint(-256, 256)
    elif r < 0.55:
        v = (1 << rng.randint(0, 63)) + rng.choice((-1, 0, 1))
        v = -v if rng.random() < 0.5 else v
    else:
        return rng.randint(lo, hi)
    return min(max(v, lo), hi)


def _random_array(rng: random.Random, arg: Arg) -> list[int]:
    lo, hi = arg.elem_range
    lmin, lmax = arg.len_range
    if rng.random() < 0.3:
        n = rng.choice([x for x in (0, 1, 2, 3, 4, 5, 7, 8, 16, lmin, lmax) if lmin <= x <= lmax])
    else:
        n = rng.randint(lmin, min(lmax, 64)) if rng.random() < 0.7 else rng.randint(lmin, lmax)
    shape = rng.random()
    values = [_random_int(rng, lo, hi) for _ in range(n)]
    if shape < 0.1:
        values.sort()
    elif shape < 0.2:
        values.sort(reverse=True)
    elif shape < 0.25 and values:
        values = [values[0]] * n
    return values


def _edge_arrays(arg: Arg) -> list[list[int]]:
    lo, hi = arg.elem_range
    lmin, lmax = arg.len_range
    cands = [[], [0], [lo], [hi], [hi, lo], [lo, hi], [-1, 0, 1], [hi] * 3, [lo] * 3, list(range(8))]
    return [a for a in cands if lmin <= len(a) <= lmax and all(lo <= v <= hi for v in a)]


def generate_inputs(spec: FunctionSpec, count: int, seed: int = 0) -> list[dict]:
    """`count` deterministic inputs: edge-value combinations first, then random."""
    given = [a for a in spec.args if a.name not in spec.length_args]
    pools = [_edge_arrays(a) if a.type == "int32_array" else edge_values(*_bounds(a))[:8] for a in given]
    inputs = [dict(zip((a.name for a in given), combo))
              for combo in itertools.islice(itertools.product(*pools), count // 4)]
    rng = random.Random(seed)
    while len(inputs) < count:
        inputs.append({a.name: _random_array(rng, a) if a.type == "int32_array" else _random_int(rng, *_bounds(a))
                       for a in given})
    return inputs


def fuzz_check(spec: FunctionSpec, reference: Path, candidate: Path, count: int, seed: int,
               timeout: float, shrink: bool = True) -> CheckResult:
    inputs = generate_inputs(spec, count, seed)
    # The benchmark's own C runs in-process; anyone else's in a child process.
    ref = reference_function(reference, spec, timeout)
    expected = ref.many(inputs)
    result = compare(spec, inputs, expected, candidate, timeout)
    ce = result.counterexample
    if shrink and ce is not None and ce.kind == "mismatch":
        result.counterexample = shrink_counterexample(spec, ref, candidate, ce, timeout)
    return result


def _variants(spec: FunctionSpec, args: dict) -> list[dict]:
    """Simpler inputs to try, simplest first; all inside the spec's ranges."""
    out = []
    for arg in spec.args:
        if arg.name not in args:
            continue
        v = args[arg.name]
        if arg.type == "int32_array":
            lo, hi = arg.elem_range
            n = len(v)
            new = []
            if n // 2 >= arg.len_range[0]:
                new += [v[: n // 2], v[n // 2:]]
            if n - 1 >= arg.len_range[0]:
                new += [v[:i] + v[i + 1:] for i in range(n)]
            new += [v[:i] + [s] + v[i + 1:] for i, x in enumerate(v) for s in (0, x // 2)
                    if s != x and lo <= s <= hi]
        else:
            lo, hi = _bounds(arg)
            new = [s for s in (0, 1, -1, v // 2, v - (v > 0) + (v < 0)) if s != v and lo <= s <= hi]
            new.sort(key=abs)
        out += [{**args, arg.name: s} for s in new]
    return out[:400]


def shrink_counterexample(spec: FunctionSpec, ref: NativeFunction | IsolatedFunction, candidate: Path, ce: Counterexample,
                          timeout: float, max_rounds: int = 40) -> Counterexample:
    """Greedily simplify a mismatching input while it still mismatches."""
    for _ in range(max_rounds):
        variants = _variants(spec, ce.args)
        if not variants:
            break
        expected = ref.many(variants)
        run = run_isolated(candidate, spec, variants, timeout)
        for args, want, got in zip(variants, expected, run.outputs):
            if want != got:
                ce = Counterexample(spec.name, args, want, got)
                break
        else:
            break
    return ce
