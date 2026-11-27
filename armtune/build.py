"""Compile C to assembly, and assemble .s / compile .c into .dylib, with Apple clang."""

from __future__ import annotations

import hashlib
import platform
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from armtune import BENCH_DIR, RESULTS_DIR

BASELINE_DIR = BENCH_DIR / "baselines"
BUILD_DIR = RESULTS_DIR / "build"
ARCH_FLAGS = ["-arch", "arm64"]


class BuildError(Exception):
    """clang failed; `stderr` holds its message (fed back to the agent later)."""

    def __init__(self, cmd: list[str], stderr: str):
        super().__init__(f"{' '.join(cmd)}\n{stderr}")
        self.stderr = stderr


@dataclass
class Baseline:
    name: str
    opt: str
    asm: Path
    dylib: Path


def check_host() -> None:
    """ArmTune targets macOS arm64 only."""
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise RuntimeError(f"ArmTune needs macOS arm64, got {platform.system()} {platform.machine()}")


def _run(cmd: list[str], timeout: float | None = None) -> None:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise BuildError(cmd, f"clang did not finish within {timeout:.0f}s") from None
    if proc.returncode != 0:
        raise BuildError(cmd, proc.stderr)


def compile_to_asm(c_file: Path, opt: str, out: Path, clang: str = "clang", timeout: float | None = None) -> Path:
    """clang -<opt> -S: C source -> ARM64 assembly."""
    out.parent.mkdir(parents=True, exist_ok=True)
    _run([clang, f"-{opt}", "-S", *ARCH_FLAGS, "-o", str(out), str(c_file)], timeout)
    return out


def build_dylib(source: Path, out: Path | None = None, clang: str = "clang", flags: tuple[str, ...] = ()) -> Path:
    """Build a shared library from one .c or .s file.

    By default the output name includes a hash of the source (and any extra flags), so
    a rebuilt library never collides with one already loaded by ctypes (dlopen caches
    by path).
    """
    if out is None:
        digest = hashlib.sha256(source.read_bytes() + " ".join(flags).encode()).hexdigest()[:12]
        out = BUILD_DIR / f"{source.stem}.{digest}.dylib"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.dylib")
    _run([clang, "-dynamiclib", *ARCH_FLAGS, *flags, "-o", str(tmp), str(source)])
    tmp.replace(out)
    return out


def build_baselines(name: str, c_file: Path, opt_levels: list[str], clang: str = "clang",
                    out_dir: Path | None = None) -> list[Baseline]:
    """Write <out_dir>/<name>.<opt>.s (benchmarks/baselines by default) and a .dylib assembled from each .s.

    The dylib is built from the generated assembly, not the C, so baselines go
    through the same assemble path as LLM candidates.
    """
    out_dir = out_dir or BASELINE_DIR
    out = []
    for opt in opt_levels:
        asm = compile_to_asm(c_file, opt, out_dir / f"{name}.{opt}.s", clang)
        out.append(Baseline(name, opt, asm, build_dylib(asm, clang=clang)))
    return out


# Untrusted assembly must stay a pure function: no system calls, no pulling in other
# files at assembly time, and (checked after linking) no imported symbols.
_FORBIDDEN = re.compile(r"^\s*(?:\w+:\s*)?(svc|hvc|smc|\.include|\.incbin)\b", re.I | re.M)


def lint_candidate(asm_text: str) -> str | None:
    """Reason to reject candidate source before assembling it, or None."""
    m = _FORBIDDEN.search(asm_text)
    if m:
        return f"`{m.group(1)}` is not allowed: the function must be self-contained"
    return None


# A C candidate may include only these headers: an #include of any other path would let
# untrusted code pull local files (an .env, say) into compiler errors that go back to the model.
C_HEADERS = {"stdint.h", "stddef.h", "stdbool.h", "limits.h", "arm_neon.h"}
_C_DIRECTIVE = re.compile(r"^\s*(?:#|%:)\s*(\w+)(.*)$", re.M)
_C_FORBIDDEN = re.compile(r"\b(asm|__asm|__asm__|_Pragma|__has_include|__has_include_next|__has_embed)\b|\?\?=")


def lint_c_candidate(c_text: str) -> str | None:
    """Reason to reject a C candidate before compiling it, or None.

    The C must be plain C compiled exactly like the baseline: no inline assembly (that is
    the assembly target's job), no pragmas (they could change the optimisation level), and
    no includes beyond a few standard headers.
    """
    for m in _C_DIRECTIVE.finditer(c_text):
        d, rest = m.group(1), m.group(2).strip()
        if d in ("include", "import", "include_next", "embed"):
            hdr = re.fullmatch(r"<([\w/.]+)>", rest)
            if d != "include" or not hdr or hdr.group(1) not in C_HEADERS:
                return (f"`#{d} {rest}` is not allowed: include only "
                        f"{', '.join(f'<{h}>' for h in sorted(C_HEADERS))}")
        elif d == "pragma":
            return "`#pragma` is not allowed: the C is compiled with clang -O3 exactly like the baseline"
        elif d not in ("define", "undef", "if", "ifdef", "ifndef", "elif", "else", "endif"):
            return f"preprocessor directive `#{d}` is not allowed"
    if m := _C_FORBIDDEN.search(c_text):
        return f"`{m.group(0)}` is not allowed: write plain C (intrinsics from <arm_neon.h> are fine)"
    return None


def _nm(args: list[str], dylib: Path) -> list[str]:
    proc = subprocess.run(["nm", *args, str(dylib)], capture_output=True, text=True)
    return [line.split()[-1] for line in proc.stdout.splitlines() if line.strip()]


def check_linked_symbols(dylib: Path, function: str) -> str | None:
    """Reason to reject a built candidate library, or None.

    It must import nothing (so it cannot call into libc or anything else) and must
    export the expected function.
    """
    imported = _nm(["-u"], dylib)
    if imported:
        return f"references external symbols {imported}; the function must be self-contained"
    if f"_{function}" not in _nm(["-gU"], dylib):
        return f"does not export `_{function}` (add `.globl _{function}` and the `_{function}:` label)"
    return None
