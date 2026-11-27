"""Exhaustive check: run the original and the candidate on every input in the spec's ranges.

When a function's whole input space is small enough (one 32-bit argument is 2^32 inputs,
a few minutes), comparing every input is a complete proof of equality, no Z3 model needed.

How it runs:
- A small C driver is generated from the spec (trusted: types and bounds come from the
  validated spec, never from the candidate). It loads both libraries with dlopen and calls
  them through function pointers, so the code checked is exactly the built library.
- The driver, and so the untrusted candidate, runs only in a child process: with a time
  limit, no stdin, an empty environment, no file writes (RLIMIT_FSIZE 0), no core dumps
  and a CPU-time cap. The candidate library must already have passed `verify`'s checks
  (lint: no system calls; link: no imported symbols).
- Stateful candidates: a library with writable data (say, a table built on the first call)
  could in principle answer differently depending on earlier calls. Then the check runs
  twice in fresh processes, ascending and descending, and the driver hashes the writable
  data after the first call and at the end of each pass. All four hashes must match: the
  state settles to the same table whichever input comes first, and later calls never
  change it.
"""

from __future__ import annotations

import os
import resource
import subprocess
import tempfile
from dataclasses import dataclass
from math import prod
from pathlib import Path

from armtune.build import BUILD_DIR, BuildError, _run
from armtune.spec import INT_BOUNDS, FunctionSpec
from armtune.verify import Counterexample

C_TYPES = {"int32": "int32_t", "uint32": "uint32_t", "int64": "int64_t", "uint64": "uint64_t"}
# 2^32 + a little: one full 32-bit argument, or several small ranges.
DEFAULT_LIMIT = 2**32 + 2**20
PROGRESS_EVERY = 1 << 24


class NotEligible(Exception):
    """The spec has array arguments, or more inputs than the limit."""


@dataclass
class ExhaustiveResult:
    passed: bool
    checked: int
    total: int
    stateful: bool
    message: str
    counterexample: Counterexample | None = None
    seconds: float = 0.0


def input_space(spec: FunctionSpec) -> list[tuple[str, str, int, int]]:
    """(name, type, lo, hi) for each argument; raises NotEligible for array arguments."""
    out = []
    for a in spec.args:
        if a.type not in C_TYPES:
            raise NotEligible(f"{spec.name}: argument {a.name!r} is an array; arrays can't be enumerated")
        lo, hi = a.range or INT_BOUNDS[a.type]
        out.append((a.name, a.type, lo, hi))
    return out


def count_inputs(spec: FunctionSpec) -> int:
    return prod(hi - lo + 1 for _, _, lo, hi in input_space(spec))


def driver_source(spec: FunctionSpec) -> str:
    """C source of the checking driver for this spec."""
    space = input_space(spec)
    ret = C_TYPES[spec.returns]
    params = ", ".join(C_TYPES[t] for _, t, _, _ in space) or "void"
    total = count_inputs(spec)
    decode, call_args, prints = [], [], []
    for i, (name, t, lo, hi) in enumerate(space):
        size = hi - lo + 1
        last = i == len(space) - 1
        off = "k" if last else f"(k % {size}ull)"
        # lo as its 64-bit pattern; adding the offset mod 2^64 and narrowing gives lo + off.
        decode.append(f"        {C_TYPES[t]} a{i} = ({C_TYPES[t]})({lo % 2**64}ull + {off});")
        if not last:
            decode.append(f"        k /= {size}ull;")
        call_args.append(f"a{i}")
        fmt = "%lld" if t.startswith("int") else "%llu"
        cast = "(long long)" if t.startswith("int") else "(unsigned long long)"
        prints.append((f"{name}={fmt}", f"{cast}a{i}"))
    rfmt, rcast = ("%lld", "(long long)") if spec.returns.startswith("int") else ("%llu", "(unsigned long long)")
    arg_fmt = " ".join(p[0] for p in prints)
    arg_vals = "".join(f", {p[1]}" for p in prints)
    return f"""\
#include <dlfcn.h>
#include <mach-o/dyld.h>
#include <mach-o/getsect.h>
#include <mach-o/loader.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef {ret} (*fn_t)({params});

/* FNV-1a over the candidate's writable sections (__DATA), so the parent can see whether
   that state depends on the order of calls. */
static uint64_t state_hash(const void *addr) {{
    Dl_info info;
    if (!dladdr(addr, &info)) return 0;
    const struct mach_header_64 *mh = (const struct mach_header_64 *)info.dli_fbase;
    const struct load_command *lc = (const struct load_command *)(mh + 1);
    uint64_t h = 1469598103934665603ull;
    for (uint32_t c = 0; c < mh->ncmds; c++) {{
        if (lc->cmd == LC_SEGMENT_64) {{
            const struct segment_command_64 *seg = (const struct segment_command_64 *)lc;
            if (strncmp(seg->segname, "__DATA", 16) == 0) {{
                const struct section_64 *s = (const struct section_64 *)(seg + 1);
                for (uint32_t j = 0; j < seg->nsects; j++) {{
                    unsigned long size = 0;
                    char sect[17] = {{0}};
                    memcpy(sect, s[j].sectname, 16);
                    const uint8_t *p = getsectiondata(mh, "__DATA", sect, &size);
                    for (unsigned long b = 0; p && b < size; b++) h = (h ^ p[b]) * 1099511628211ull;
                }}
            }}
        }}
        lc = (const struct load_command *)((const char *)lc + lc->cmdsize);
    }}
    return h;
}}

int main(int argc, char **argv) {{
    if (argc != 4) return 2;
    void *rl = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
    void *cl = dlopen(argv[2], RTLD_NOW | RTLD_LOCAL);
    if (!rl || !cl) {{ fprintf(stderr, "dlopen: %s\\n", dlerror()); return 3; }}
    fn_t ref = (fn_t)dlsym(rl, "{spec.name}");
    fn_t cand = (fn_t)dlsym(cl, "{spec.name}");
    if (!ref || !cand) {{ fprintf(stderr, "dlsym: %s\\n", dlerror()); return 3; }}
    int down = argv[3][0] == 'd';
    const uint64_t total = {total}ull;
    for (uint64_t i = 0; i < total; i++) {{
        uint64_t k = down ? total - 1 - i : i;
{chr(10).join(decode)}
        if ((i & {PROGRESS_EVERY - 1}ull) == 0) {{ printf("AT %llu\\n", (unsigned long long)i); fflush(stdout); }}
        {ret} want = ref({", ".join(call_args)});
        {ret} got = cand({", ".join(call_args)});
        if (i == 0) {{ printf("STATE0 %llu\\n", (unsigned long long)state_hash((void *)cand)); fflush(stdout); }}
        if (want != got) {{
            printf("MISMATCH {arg_fmt} want={rfmt} got={rfmt}\\n"{arg_vals}, {rcast}want, {rcast}got);
            return 1;
        }}
    }}
    printf("STATE1 %llu\\n", (unsigned long long)state_hash((void *)cand));
    printf("OK %llu\\n", (unsigned long long)total);
    return 0;
}}
"""


def build_driver(spec: FunctionSpec, clang: str = "clang") -> Path:
    src = driver_source(spec)
    out_dir = BUILD_DIR / "exhaustive"
    out_dir.mkdir(parents=True, exist_ok=True)
    c = out_dir / f"{spec.name}_driver.c"
    c.write_text(src)
    exe = out_dir / f"{spec.name}_driver"
    _run([clang, "-O2", "-arch", "arm64", "-o", str(exe), str(c)], timeout=120)
    return exe


def _limit_child(cpu_seconds: int):
    def apply() -> None:
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))  # no file writes
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return apply


@dataclass
class _Pass:
    ok: bool
    last_at: int
    states: list[int]
    mismatch: str | None
    error: str | None


def _run_pass(exe: Path, ref: Path, cand: Path, direction: str, timeout: float) -> _Pass:
    # Output goes through a pipe: the child may not write files at all (RLIMIT_FSIZE 0).
    try:
        proc = subprocess.run(
            [str(exe), str(ref), str(cand), direction],
            stdin=subprocess.DEVNULL, capture_output=True,
            env={}, cwd=tempfile.gettempdir(), timeout=timeout,
            preexec_fn=_limit_child(int(timeout) + 5), close_fds=True,
        )
        code, err, raw = proc.returncode, proc.stderr.decode(errors="replace").strip()[-500:], proc.stdout
    except subprocess.TimeoutExpired as e:
        code, err, raw = None, f"no result within {timeout:g}s", e.stdout
    lines = (raw or b"").decode(errors="replace").splitlines()
    last_at, states, mismatch, ok = 0, [], None, False
    for line in lines:
        tag, _, rest = line.partition(" ")
        if tag == "AT":
            last_at = int(rest)
        elif tag in ("STATE0", "STATE1"):
            states.append(int(rest))
        elif tag == "MISMATCH":
            mismatch = rest
        elif tag == "OK":
            ok = True
    if code == 0 and ok:
        return _Pass(True, last_at, states, None, None)
    if mismatch is not None:
        return _Pass(False, last_at, states, mismatch, None)
    if code is None:
        return _Pass(False, last_at, states, None, err)
    what = f"killed by signal {-code}" if code < 0 else f"exit code {code}"
    return _Pass(False, last_at, states, None, f"{what} {err}".strip())


def has_writable_data(dylib: Path) -> bool:
    """True if the library has a non-empty section in the __DATA segment."""
    proc = subprocess.run(["otool", "-l", str(dylib)], capture_output=True, text=True, timeout=60)
    seg, size_seen = None, False
    for line in proc.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0] == "segname":
            seg = parts[1]
        elif len(parts) == 2 and parts[0] == "size" and seg == "__DATA" and int(parts[1], 16) > 0:
            size_seen = True
    return size_seen


def _counterexample(spec: FunctionSpec, mismatch: str) -> Counterexample:
    fields = dict(f.split("=", 1) for f in mismatch.split())
    args = {a.name: int(fields[a.name]) for a in spec.args}
    return Counterexample(spec.name, args, int(fields["want"]), int(fields["got"]))


def exhaustive_check(spec: FunctionSpec, reference: Path, candidate: Path, clang: str = "clang",
                     timeout: float = 3600, limit: int = DEFAULT_LIMIT) -> ExhaustiveResult:
    """Compare `candidate` with `reference` on every input in the spec's ranges.

    `candidate` must be a library that already passed `verify` (lint and linked-symbol checks).
    """
    import time

    total = count_inputs(spec)
    if total > limit:
        raise NotEligible(f"{spec.name}: {total:,} inputs, more than the limit of {limit:,}")
    try:
        exe = build_driver(spec, clang)
    except BuildError as e:
        raise RuntimeError(f"could not build the checking driver: {e.stderr}") from None
    stateful = has_writable_data(candidate)
    start = time.monotonic()
    passes = []
    for direction in (("up", "down") if stateful else ("up",)):
        p = _run_pass(exe, reference, candidate, direction, timeout)
        passes.append(p)
        if not p.ok:
            secs = time.monotonic() - start
            if p.mismatch:
                ce = _counterexample(spec, p.mismatch)
                return ExhaustiveResult(False, 0, total, stateful, f"mismatch ({direction} pass): {ce}", ce, secs)
            done = f"after about {p.last_at:,} of {total:,} inputs"
            return ExhaustiveResult(False, p.last_at, total, stateful,
                                    f"{direction} pass stopped {done}: {p.error}", None, secs)
    secs = time.monotonic() - start
    if stateful:
        hashes = [h for p in passes for h in p.states]
        if len(hashes) != 4 or len(set(hashes)) != 1:
            return ExhaustiveResult(False, total, total, True,
                                    "every input matched, but the candidate's writable state differed between "
                                    "passes or changed after the first call, so its results may depend on call order",
                                    None, secs)
        note = (f"all {total:,} inputs match, ascending and descending in fresh processes; its writable "
                "state is the same after the first call and at the end of both passes")
    else:
        note = f"all {total:,} inputs match (no writable state)"
    return ExhaustiveResult(True, total, total, stateful, note, None, secs)
