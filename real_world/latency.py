"""Latency (chained calls) for clang -O3, Gemini's best candidate and Claude's, side by side.

Gemini's best comes from the results database (the optimize:reputed runs); Claude's from
real_world/claude/. All three are timed round-robin in the same process (armtune.bench).

    taskpolicy -c utility .venv/bin/python real_world/latency.py [function ...]
"""

from __future__ import annotations

import sqlite3
import sys
import time
from pathlib import Path

from armtune import REPO_ROOT
from armtune.bench import baseline_dylib, time_dylibs
from armtune.build import build_dylib
from armtune.spec import load_config, load_spec

HERE = Path(__file__).parent
SPECS = HERE / "reputed" / ".armtune" / "specs"
FUNCTIONS = ["fmix32", "fmix64", "XXH32_round", "XXH32_avalanche", "XXH64_avalanche", "generic_fls",
             "generic___ffs", "__sw_hweight32", "musl_isdigit", "musl_toupper", "sqlite3VarintLen"]
BREAK_SECONDS = 30


def gemini_best(db: sqlite3.Connection, name: str) -> str:
    """The fastest verified Gemini round for this function (any run)."""
    row = db.execute("SELECT a.asm FROM attempts a JOIN runs r ON a.run_id = r.id "
                     "WHERE r.experiment = 'optimize:reputed' AND r.function = ? AND a.status = 'passed' "
                     "ORDER BY a.speedup DESC LIMIT 1", (name,)).fetchone()
    return row[0]


def main(names: list[str]) -> None:
    cfg = load_config()
    db = sqlite3.connect(REPO_ROOT / "results" / "armtune.db")
    out = HERE / "latency_build"
    out.mkdir(exist_ok=True)
    print(f"{'function':<18} {'clang ns':>9} {'gemini ns':>10} {'claude ns':>10} {'gemini':>7} {'claude':>7}")
    for k, name in enumerate(names or FUNCTIONS):
        if k:
            time.sleep(BREAK_SECONDS)
        spec = load_spec(SPECS / f"{name}.yaml")
        gem = out / f"{name}.gemini.s"
        gem.write_text(gemini_best(db, name))
        libs = [baseline_dylib(spec, "O3", cfg), build_dylib(gem, clang=cfg.clang),
                build_dylib(HERE / "claude" / f"{name}.s", clang=cfg.clang)]
        base, g, c = time_dylibs(spec, libs, cfg, latency=True)
        print(f"{name:<18} {base.median_ns:9.3f} {g.median_ns:10.3f} {c.median_ns:10.3f} "
              f"{base.median_ns / g.median_ns:6.2f}x {base.median_ns / c.median_ns:6.2f}x", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
