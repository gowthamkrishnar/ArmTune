"""Load a .dylib with ctypes and call a benchmark function by name.

`run_isolated` does the same in a child process (`python -m armtune.runner`) with a
timeout, so a crashing or looping candidate cannot take down the caller.
"""

from __future__ import annotations

import ctypes
import json
import signal
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from armtune.spec import FunctionSpec

CTYPES = {
    "int32": ctypes.c_int32,
    "uint32": ctypes.c_uint32,
    "int64": ctypes.c_int64,
    "uint64": ctypes.c_uint64,
    "int32_array": ctypes.POINTER(ctypes.c_int32),
}


class NativeFunction:
    """A spec'd function inside a loaded shared library.

    Call with the spec's non-length args by name; array length args are filled in.
    """

    def __init__(self, dylib: Path, spec: FunctionSpec, symbol: str | None = None):
        self.spec = spec
        self.lib = ctypes.CDLL(str(dylib))
        # ctypes adds the Mach-O leading underscore itself.
        self.fn = getattr(self.lib, symbol or spec.name)
        self.fn.argtypes = [CTYPES[a.type] for a in spec.args]
        self.fn.restype = CTYPES[spec.returns]

    def __call__(self, **kwargs: int | list[int]) -> int:
        lengths = self.spec.length_args
        call_args = []
        for arg in self.spec.args:
            if arg.name in lengths:
                call_args.append(len(kwargs[lengths[arg.name]]))
            elif arg.type == "int32_array":
                values = kwargs[arg.name]
                # Never pass NULL, even for an empty array.
                buf = (ctypes.c_int32 * max(len(values), 1))(*values)
                call_args.append(ctypes.cast(buf, CTYPES["int32_array"]))
            else:
                call_args.append(kwargs[arg.name])
        return self.fn(*call_args)

    def many(self, inputs: list[dict]) -> list[int]:
        return [self(**args) for args in inputs]


def load_function(dylib: Path, spec: FunctionSpec) -> NativeFunction:
    return NativeFunction(dylib, spec)


class OriginalFailed(Exception):
    """The original C crashed or hung on an input (code from outside the benchmark)."""


class IsolatedFunction:
    """Like NativeFunction, but every batch of calls runs in a child process with a timeout."""

    def __init__(self, dylib: Path, spec: FunctionSpec, timeout: float):
        self.dylib, self.spec, self.timeout = dylib, spec, timeout

    def __call__(self, **kwargs: int | list[int]) -> int:
        return self.many([kwargs])[0]

    def many(self, inputs: list[dict]) -> list[int]:
        run = run_isolated(self.dylib, self.spec, inputs, self.timeout)
        if not run.ok:
            what = "crashed" if run.error == "crash" else "did not finish"
            raise OriginalFailed(f"the original {self.spec.name} {what} on {inputs[len(run.outputs)]} ({run.detail})")
        return run.outputs


def reference_function(dylib: Path, spec: FunctionSpec, timeout: float) -> NativeFunction | IsolatedFunction:
    """The original C as a callable: in-process for the benchmark's own functions, which are ours
    and checked free of undefined behaviour, and in a child process for anyone else's code."""
    return NativeFunction(dylib, spec) if spec.source is None else IsolatedFunction(dylib, spec, timeout)


@dataclass
class IsolatedRun:
    """Outputs of a child-process run, in input order.

    If the child crashed or timed out, `outputs` stops just before the input that
    caused it, so `inputs[len(outputs)]` is the culprit.
    """

    outputs: list[int] = field(default_factory=list)
    error: str | None = None  # "crash" | "timeout" | None
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.error is None


def run_isolated(dylib: Path, spec: FunctionSpec, inputs: list[dict], timeout: float) -> IsolatedRun:
    job = json.dumps({"dylib": str(dylib), "spec": spec.model_dump(), "inputs": inputs})
    cmd = [sys.executable, "-m", "armtune.runner"]
    try:
        proc = subprocess.run(cmd, input=job.encode(), capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        # Output captured before a timeout is always bytes.
        return IsolatedRun(_parse(e.stdout), "timeout", f"no result within {timeout:g}s")
    outputs = _parse(proc.stdout)
    if proc.returncode == 0 and len(outputs) == len(inputs):
        return IsolatedRun(outputs)
    if proc.returncode < 0:
        detail = f"killed by {signal.Signals(-proc.returncode).name}"
    else:
        detail = f"exit code {proc.returncode}: {proc.stderr.decode(errors='replace').strip()[-500:]}"
    return IsolatedRun(outputs, "crash", detail)


def _parse(stdout: bytes | None) -> list[int]:
    # Drop a possibly half-written last line.
    lines = (stdout or b"").decode().split("\n")[:-1]
    return [int(line) for line in lines]


def _worker() -> None:
    job = json.load(sys.stdin)
    fn = NativeFunction(Path(job["dylib"]), FunctionSpec.model_validate(job["spec"]))
    out = sys.stdout
    for args in job["inputs"]:
        out.write(f"{fn(**args)}\n")
        # Flush per call so the parent knows which input crashed or hung.
        out.flush()


if __name__ == "__main__":
    _worker()
