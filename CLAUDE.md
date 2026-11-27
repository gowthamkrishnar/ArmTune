# CLAUDE.md

Rules for the coding agent working on ArmTune.

1. Read SPEC.md before every task. Follow the repo structure exactly.
2. Work on one phase only. Stop when its "Done when" check passes and report.
3. Write pytest tests for every module in armtune/ before moving on.
4. Never mark an LLM-generated assembly result as correct without running verification.
5. Run all candidate code in a subprocess with a timeout.
6. Keep API keys in a .env file; never commit it.
7. Target macOS arm64 with Apple clang only. Check `uname -m` returns arm64.
8. Small commits with clear messages, one per task.

## Conventions

- Setup: `python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'`
- Tests: `.venv/bin/pytest`
- Benchmark functions must be free of undefined behaviour for every input in their
  spec's ranges (no signed overflow, no out-of-range shifts), so the original is a
  well-defined reference for fuzzing.
- Signatures: integer arguments (`int32`, `uint32`, `int64`, `uint64`), read-only
  `int32_array` arguments paired with an `int32` length argument, integer return.
- `armtune/spec.py` holds the pydantic models for benchmark specs and configs, and
  `armtune/project.py` runs ArmTune on other people's C projects (`armtune scan`,
  `armtune optimize`). They are the two modules added beyond the SPEC.md layout.
- Code from outside `benchmarks/` is untrusted: the original runs in a child process too
  (`runner.reference_function`), and nothing in the user's project is ever modified.
