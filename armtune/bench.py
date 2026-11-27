"""Timing harness: median ns per call, measured in C with mach_absolute_time.

For each function we generate a small C driver with a fixed set of inputs baked in.
The driver dlopens every library under test, calibrates a batch size so one sample
lasts well above the timer's resolution, then takes samples round-robin across the
libraries (so drift and thermal changes hit all of them equally) and prints the
median ns per call for each. It runs as a child process with a timeout, like all
candidate code.

Two modes. Throughput (the default): the calls are independent, so the core overlaps
them and short functions all reach the same floor of about one call's overhead.
Latency: each call's first argument is XORed with (previous results & chain_mask),
where chain_mask is 0 at run time but unknown to the compiler, so every call waits for
the one before it and the length of the function's dependency chain is what is timed.
"""

from __future__ import annotations

import hashlib
import json
import statistics
import subprocess
from dataclasses import dataclass
from pathlib import Path

from armtune.build import ARCH_FLAGS, BUILD_DIR, BuildError, build_baselines, build_dylib
from armtune.spec import Config, FunctionSpec
from armtune.verify.fuzz import generate_inputs

C_TYPES = {"int32": "int32_t", "uint32": "uint32_t", "int64": "int64_t", "uint64": "uint64_t",
           "int32_array": "const int32_t *"}
TIMING_SEED = 12345
SAMPLE_TARGET_NS = 200_000  # each sample should take at least this long

DRIVER = r"""
#include <dlfcn.h>
#include <mach/mach_time.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef {ret} (*fn_t)({params});
#define NIN {nin}
{data}
uint64_t chain_mask; /* always 0; external, so the compiler cannot fold it away */

static uint64_t run_batch(fn_t f, uint64_t reps) {{
    uint64_t acc = 0;
    for (uint64_t r = 0; r < reps; r++)
        for (int i = 0; i < NIN; i++)
            acc += (uint64_t)f({call_args});
    return acc;
}}

static int cmp_double(const void *a, const void *b) {{
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}}

/* argv: symbol max_samples max_seconds dylib... */
int main(int argc, char **argv) {{
    if (argc < 5) return 2;
    /* Ask for a performance core so runs are not split across P and E cores. */
    pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
    int nlib = argc - 4, max_samples = atoi(argv[2]);
    double max_seconds = atof(argv[3]);
    fn_t fns[nlib];
    uint64_t reps[nlib];
    double *samples[nlib];
    mach_timebase_info_data_t tb;
    mach_timebase_info(&tb);
    double ns_per_tick = (double)tb.numer / tb.denom;
    volatile uint64_t sink = 0;

    for (int j = 0; j < nlib; j++) {{
        void *h = dlopen(argv[4 + j], RTLD_NOW | RTLD_LOCAL);
        if (!h) {{ fprintf(stderr, "%s\n", dlerror()); return 3; }}
        fns[j] = (fn_t)dlsym(h, argv[1]);
        if (!fns[j]) {{ fprintf(stderr, "%s\n", dlerror()); return 3; }}
        samples[j] = malloc(sizeof(double) * max_samples);
        /* Warm up, then double the batch until one sample is long enough. */
        sink += run_batch(fns[j], 1);
        reps[j] = 1;
        for (;;) {{
            uint64_t t0 = mach_absolute_time();
            sink += run_batch(fns[j], reps[j]);
            double ns = (mach_absolute_time() - t0) * ns_per_tick;
            if (ns >= {target} || reps[j] >= (1u << 24)) break;
            reps[j] *= 2;
        }}
    }}

    uint64_t start = mach_absolute_time();
    int n = 0;
    while (n < max_samples) {{
        for (int k = 0; k < nlib; k++) {{
            int j = (k + n) % nlib; /* rotate order each round */
            uint64_t t0 = mach_absolute_time();
            sink += run_batch(fns[j], reps[j]);
            uint64_t t1 = mach_absolute_time();
            samples[j][n] = (t1 - t0) * ns_per_tick / ((double)reps[j] * NIN);
        }}
        n++;
        if (n >= 15 && (mach_absolute_time() - start) * ns_per_tick > max_seconds * 1e9) break;
    }}

    for (int j = 0; j < nlib; j++) {{
        qsort(samples[j], n, sizeof(double), cmp_double);
        double med = n % 2 ? samples[j][n / 2] : (samples[j][n / 2 - 1] + samples[j][n / 2]) / 2;
        printf("{{\"median_ns\": %.6f, \"min_ns\": %.6f, \"samples\": %d}}\n", med, samples[j][0], n);
    }}
    return sink == 42 ? 1 : 0;
}}
"""


@dataclass
class Timing:
    median_ns: float
    min_ns: float
    samples: int


@dataclass
class Comparison:
    baseline: Timing
    candidate: Timing

    @property
    def speedup(self) -> float:
        """> 1 means the candidate is faster than the baseline."""
        return self.baseline.median_ns / self.candidate.median_ns


def _c_int(v: int) -> str:
    return f"({v + 1}LL - 1)" if v < 0 else f"{v}ULL"


def driver_source(spec: FunctionSpec, inputs: list[dict], latency: bool = False) -> str:
    lengths = spec.length_args
    data, call_args = [], []
    for arg in spec.args:
        ctype = C_TYPES[arg.type]
        if arg.name in lengths:
            call_args.append(f"len_{lengths[arg.name]}[i]")
        elif arg.type == "int32_array":
            arrays = [x[arg.name] for x in inputs]
            flat = [v for a in arrays for v in a] or [0]
            offsets, pos = [], 0
            for a in arrays:
                offsets.append(pos)
                pos += len(a)
            data.append(f"static const int32_t data_{arg.name}[] = {{{', '.join(f'(int32_t){_c_int(v)}' for v in flat)}}};")
            data.append(f"static const int off_{arg.name}[NIN] = {{{', '.join(map(str, offsets))}}};")
            data.append(f"static const int32_t len_{arg.name}[NIN] = {{{', '.join(str(len(a)) for a in arrays)}}};")
            call_args.append(f"data_{arg.name} + off_{arg.name}[i]")
        else:
            vals = ", ".join(f"({ctype}){_c_int(x[arg.name])}" for x in inputs)
            data.append(f"static const {ctype} in_{arg.name}[NIN] = {{{vals}}};")
            call_args.append(f"in_{arg.name}[i]")
    if latency:
        first = next((k for k, a in enumerate(spec.args) if a.type != "int32_array" and a.name not in lengths), None)
        if first is None:
            raise ValueError(f"{spec.name}: latency timing needs a scalar argument to chain through")
        ctype = C_TYPES[spec.args[first].type]
        call_args[first] = f"({ctype})({call_args[first]} ^ (acc & chain_mask))"
    return DRIVER.format(
        ret=C_TYPES[spec.returns], params=", ".join(C_TYPES[a.type] for a in spec.args),
        nin=len(inputs), data="\n".join(data), call_args=", ".join(call_args), target=SAMPLE_TARGET_NS)


def build_driver(spec: FunctionSpec, cfg: Config, latency: bool = False) -> Path:
    src = driver_source(spec, generate_inputs(spec, cfg.timing_inputs, TIMING_SEED), latency)
    digest = hashlib.sha256(src.encode()).hexdigest()[:12]
    exe = BUILD_DIR / f"timer_{spec.name}.{digest}"
    if not exe.exists():
        exe.parent.mkdir(parents=True, exist_ok=True)
        c_file = exe.with_suffix(".c")
        c_file.write_text(src)
        proc = subprocess.run([cfg.clang, "-O2", *ARCH_FLAGS, "-o", str(exe), str(c_file)],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            raise BuildError(["clang", str(c_file)], proc.stderr)
    return exe


def _time_once(exe: Path, spec: FunctionSpec, dylibs: list[Path], cfg: Config) -> list[Timing]:
    cmd = [str(exe), spec.name, str(cfg.timing_repeats), str(cfg.timing_max_seconds), *map(str, dylibs)]
    timeout = cfg.timeout_seconds + cfg.timing_max_seconds * 2 * len(dylibs)
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise RuntimeError(f"timing harness failed ({proc.returncode}): {proc.stderr.strip()}")
    return [Timing(**json.loads(line)) for line in proc.stdout.splitlines()]


def time_dylibs(spec: FunctionSpec, dylibs: list[Path], cfg: Config, latency: bool = False) -> list[Timing]:
    """Median ns per call for each library: the median over `timing_runs` processes.

    Each process times all libraries together. Separate processes average out
    per-process effects such as where the libraries land in memory.
    """
    exe = build_driver(spec, cfg, latency)
    runs = [_time_once(exe, spec, dylibs, cfg) for _ in range(cfg.timing_runs)]
    out = []
    for j in range(len(dylibs)):
        per_run = sorted(r[j].median_ns for r in runs)
        out.append(Timing(statistics.median(per_run), min(r[j].min_ns for r in runs),
                          sum(r[j].samples for r in runs)))
    return out


def baseline_dylib(spec: FunctionSpec, opt: str, cfg: Config) -> Path:
    asm = spec.baseline_asm(opt)
    if not asm.exists():
        build_baselines(spec.name, spec.c_source(), [opt], cfg.clang, asm.parent)
    return build_dylib(asm, clang=cfg.clang)


def compare_to_baseline(spec: FunctionSpec, candidate_dylib: Path, cfg: Config, opt: str = "O3",
                        latency: bool = False) -> Comparison:
    base, cand = time_dylibs(spec, [baseline_dylib(spec, opt, cfg), candidate_dylib], cfg, latency)
    return Comparison(base, cand)
