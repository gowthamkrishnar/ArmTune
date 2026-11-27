"""Pydantic models for benchmark specs (benchmarks/specs/*.yaml) and configs."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, model_validator

from armtune import BENCH_DIR, REPO_ROOT

IntType = Literal["int32", "uint32", "int64", "uint64"]
ArgType = Literal["int32", "uint32", "int64", "uint64", "int32_array"]
Category = Literal["arithmetic", "branches", "loops", "arrays", "bits"]

INT_BOUNDS: dict[str, tuple[int, int]] = {
    "int32": (-(2**31), 2**31 - 1),
    "uint32": (0, 2**32 - 1),
    "int64": (-(2**63), 2**63 - 1),
    "uint64": (0, 2**64 - 1),
}


class Arg(BaseModel):
    name: str
    type: ArgType
    range: tuple[int, int] | None = None  # integer args
    length_arg: str | None = None  # int32_array: name of the paired length arg
    elem_range: tuple[int, int] | None = None  # int32_array
    len_range: tuple[int, int] | None = None  # int32_array

    @model_validator(mode="after")
    def _check(self) -> Arg:
        if self.type == "int32_array":
            if not (self.length_arg and self.elem_range and self.len_range):
                raise ValueError(f"array arg {self.name!r} needs length_arg, elem_range, len_range")
        elif self.range is not None:
            lo, hi = INT_BOUNDS[self.type]
            if not (lo <= self.range[0] <= self.range[1] <= hi):
                raise ValueError(f"arg {self.name!r} range {self.range} outside {self.type}")
        return self


class SpecTest(BaseModel):
    args: dict[str, int | list[int]]
    expected: int


class FunctionSpec(BaseModel):
    name: str
    category: Category
    description: str = ""
    returns: IntType
    args: list[Arg]
    tests: list[SpecTest]
    # Functions from outside the benchmark (`armtune optimize`): where the C and the
    # clang baselines live. Unset for benchmarks/, which keeps its usual layout.
    source: str | None = None
    baseline_dir: str | None = None

    @model_validator(mode="after")
    def _check(self) -> FunctionSpec:
        names = {a.name for a in self.args}
        length_args = {a.length_arg for a in self.args if a.type == "int32_array"}
        for la in length_args:
            if la not in names:
                raise ValueError(f"{self.name}: length_arg {la!r} is not an argument")
        given = names - length_args
        for i, t in enumerate(self.tests):
            if set(t.args) != given:
                raise ValueError(f"{self.name}: test {i} must give exactly {sorted(given)}")
        return self

    @property
    def length_args(self) -> dict[str, str]:
        """Map length-arg name -> array-arg name."""
        return {a.length_arg: a.name for a in self.args if a.type == "int32_array"}

    def c_source(self) -> Path:
        return Path(self.source) if self.source else BENCH_DIR / "functions" / f"{self.name}.c"

    def baseline_asm(self, opt: str) -> Path:
        """Where clang's -<opt> assembly of this function is (or will be) written."""
        folder = Path(self.baseline_dir) if self.baseline_dir else BENCH_DIR / "baselines"
        return folder / f"{self.name}.{opt}.s"


def load_spec(name_or_path: str | Path) -> FunctionSpec:
    path = Path(name_or_path)
    if path.suffix != ".yaml":
        path = BENCH_DIR / "specs" / f"{name_or_path}.yaml"
    return FunctionSpec.model_validate(yaml.safe_load(path.read_text()))


def load_all_specs() -> list[FunctionSpec]:
    return [load_spec(p) for p in sorted((BENCH_DIR / "specs").glob("*.yaml"))]


class Config(BaseModel):
    model: str
    # What the model writes: "asm" (ARM64 assembly, checked as is) or "c" (a C rewrite,
    # compiled with clang -O3 like the baseline; the compiled assembly is what gets checked).
    target: Literal["asm", "c"] = "asm"
    max_rounds: int = 5
    patience: int = 2
    effort: Literal["low", "medium", "high", "xhigh", "max"] = "high"
    max_tokens: int = 32000
    fallbacks: bool = True
    min_gain: float = 0.02
    prices: dict[str, tuple[float, float]] = {}
    fuzz_count: int = 10000
    fuzz_seed: int = 0
    timing_inputs: int = 1024
    timing_repeats: int = 501
    timing_max_seconds: float = 0.5
    timing_runs: int = 3
    timeout_seconds: float = 10
    smt: bool = True
    smt_timeout_seconds: float = 60
    clang: str = "clang"
    opt_levels: list[str] = ["O0", "O2", "O3"]


def load_config(path: str | Path = REPO_ROOT / "configs" / "default.yaml") -> Config:
    return Config.model_validate(yaml.safe_load(Path(path).read_text()))
