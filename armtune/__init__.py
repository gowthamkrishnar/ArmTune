"""ArmTune: LLM-written ARM64 assembly, verified before it is trusted."""

from pathlib import Path

__version__ = "0.1.0"

REPO_ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = REPO_ROOT / "benchmarks"
RESULTS_DIR = REPO_ROOT / "results"
