"""`armtune run`, `bench`, `verify`, `exhaust`, `prove`, `recheck`, `report`, `scan`, `optimize`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from armtune.build import BuildError, build_baselines, check_host
from armtune.runner import load_function
from armtune.spec import Config, FunctionSpec, load_all_specs, load_config, load_spec


def bench_baseline(names: list[str], config_path: str | None) -> int:
    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    specs = [load_spec(n) for n in names] if names else load_all_specs()
    opts = cfg.opt_levels

    print(f"{'function':<18} {'category':<11} " + " ".join(f"{o:>9}" for o in opts))
    failures = 0
    for spec in specs:
        cells = []
        try:
            baselines = build_baselines(spec.name, spec.c_source(), opts, cfg.clang)
        except BuildError as e:
            print(f"{spec.name:<18} BUILD ERROR\n{e.stderr}")
            failures += 1
            continue
        for b in baselines:
            fn = load_function(b.dylib, spec)
            bad = [(t, got) for t in spec.tests if (got := fn(**t.args)) != t.expected]
            cells.append(f"{len(spec.tests) - len(bad)}/{len(spec.tests)}" + ("" if not bad else " X"))
            for t, got in bad:
                print(f"  {spec.name} -{b.opt}: {t.args} expected {t.expected}, got {got}")
            failures += bool(bad)
        print(f"{spec.name:<18} {spec.category:<11} " + " ".join(f"{c:>9}" for c in cells))

    print(f"\n{len(specs)} functions, {'all tests passed' if not failures else f'{failures} failing'}"
          f" at {', '.join('-' + o for o in opts)}")
    return 1 if failures else 0


def _print_verify(spec: FunctionSpec, candidate: Path, cfg: Config):
    """Verify a candidate .s, or a .c rewrite (compiled with clang -O3 first); print and return the result."""
    from armtune.verify import verify, verify_c

    r = verify_c(spec, candidate, cfg)[0] if candidate.suffix == ".c" else verify(spec, candidate, cfg)
    print(f"{spec.name}: {r.status.upper().replace('_', ' ')}  (verdict: {r.verdict})")
    print(f"  {r.message}")
    return r


def verify_cmd(name: str, candidate: str, config_path: str | None) -> int:
    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    return 0 if _print_verify(load_spec(name), Path(candidate), cfg).passed else 1


def exhaust_cmd(name: str, candidate: str, timeout: float, config_path: str | None) -> int:
    """Verify a candidate as usual, then compare it with the original on every input in range."""
    import shutil

    from armtune.build import BUILD_DIR
    from armtune.verify import reference_dylib
    from armtune.verify.exhaustive import NotEligible, exhaustive_check

    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    spec = load_spec(name)
    # Work on a copy, so nothing is written next to the candidate (a .c compiles to .O3.s beside it).
    work = BUILD_DIR / "exhaustive"
    work.mkdir(parents=True, exist_ok=True)
    src = Path(candidate)
    copy = work / f"{spec.name}_candidate{src.suffix}"
    shutil.copyfile(src, copy)
    r = _print_verify(spec, copy, cfg)
    if not r.passed or r.candidate_dylib is None:
        return 1
    try:
        ex = exhaustive_check(spec, reference_dylib(spec, cfg.clang), r.candidate_dylib, cfg.clang, timeout)
    except NotEligible as e:
        print(f"  exhaustive: not possible ({e})")
        return 1
    verdict = "proved (exhaustive)" if ex.passed else "FAILED"
    print(f"  exhaustive: {verdict} in {ex.seconds:.0f}s: {ex.message}")
    return 0 if ex.passed else 1


def bench_timing(names: list[str], candidate: str | None, config_path: str | None, latency: bool = False) -> int:
    from armtune.bench import baseline_dylib, compare_to_baseline, time_dylibs

    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    if candidate:
        if len(names) != 1:
            print("--candidate needs exactly one function name", file=sys.stderr)
            return 2
        spec = load_spec(names[0])
        # Timing is only reported for candidates that pass verification.
        v = _print_verify(spec, Path(candidate), cfg)
        if not v.passed:
            return 1
        c = compare_to_baseline(spec, v.candidate_dylib, cfg, latency=latency)
        verdict = "faster" if c.speedup > 1 else "slower"
        print(f"  clang -O3  {c.baseline.median_ns:9.3f} ns/call")
        print(f"  candidate  {c.candidate.median_ns:9.3f} ns/call  ({c.speedup:.2f}x, {verdict})")
        return 0

    specs = [load_spec(n) for n in names] if names else load_all_specs()
    opts = cfg.opt_levels
    print(f"{'function':<18} " + " ".join(f"{o + ' ns':>10}" for o in opts) + "   O0/O3")
    for spec in specs:
        t = time_dylibs(spec, [baseline_dylib(spec, o, cfg) for o in opts], cfg, latency)
        ratio = f"{t[0].median_ns / t[-1].median_ns:6.1f}x" if len(t) > 1 else ""
        print(f"{spec.name:<18} " + " ".join(f"{x.median_ns:10.3f}" for x in t) + f"  {ratio}")
    return 0


def prove_cmd(names: list[str], opts: list[str] | None, timeout: float | None, config_path: str | None) -> int:
    """Z3 proofs that clang's own -O2/-O3 output equals the original: a check of the lifter itself."""
    from armtune.build import BASELINE_DIR
    from armtune.verify.smt import smt_check

    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    specs = [load_spec(n) for n in names] if names else load_all_specs()
    opts = opts or [o for o in cfg.opt_levels if o != "O0"]
    limit = timeout or cfg.smt_timeout_seconds
    counts: dict[str, int] = {}
    print(f"Z3: clang -O0 of the C (the original) vs clang's output; {limit:.0f}s limit each\n")
    print(f"{'function':<18} {'category':<11} " + " ".join(f"{o:>16}" for o in opts) + "   note")
    for spec in specs:
        cells, notes = [], []
        for opt in opts:
            asm = BASELINE_DIR / f"{spec.name}.{opt}.s"
            if not asm.exists():
                build_baselines(spec.name, spec.c_source(), [opt], cfg.clang)
            r = smt_check(spec, asm, limit, cfg.clang)
            save_proof(spec.name, spec.category, opt, r.verdict, r.seconds, r.reason)
            counts[r.verdict] = counts.get(r.verdict, 0) + 1
            cells.append(f"{r.verdict} {r.seconds:5.1f}s")
            if r.verdict != "proved" and r.reason not in notes:
                notes.append(r.reason)
        print(f"{spec.name:<18} {spec.category:<11} " + " ".join(f"{c:>16}" for c in cells)
              + (f"   {notes[0][:90]}" if notes else ""), flush=True)
    total = sum(counts.values())
    print(f"\n{total} proofs: " + ", ".join(f"{counts.get(k, 0)} {k}" for k in ("proved", "unknown", "failed")))
    return 1 if counts.get("failed") else 0


PROOFS = Path(__file__).resolve().parent.parent / "results" / "proofs.json"


def save_proof(function: str, category: str, opt: str, verdict: str, seconds: float | None, reason: str,
               path: Path = PROOFS) -> None:
    """Keep the latest `armtune prove` verdict per (function, level) in results/proofs.json (read by the dashboard)."""
    import json
    from datetime import datetime, timezone

    rows = json.loads(path.read_text()) if path.exists() else []
    rows = [r for r in rows if (r["function"], r["opt"]) != (function, opt)]
    rows.append({"function": function, "category": category, "opt": opt, "verdict": verdict,
                 "seconds": seconds, "note": "" if verdict == "proved" else reason,
                 "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(rows, key=lambda r: (r["function"], r["opt"])), indent=1))


def recheck_cmd(run_id: int | None, config_path: str | None, db: Path | None = None) -> int:
    """Check every logged attempt that passed the fixed tests again, with fuzzing and SMT."""
    from armtune.build import BUILD_DIR
    from armtune.store import Store
    from armtune.verify import verify

    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    cfg.smt = True
    store = Store(db) if db else Store()
    rows = store.tests_passed_attempts(run_id)
    if not rows:
        print("no logged attempts passed the fixed tests" + (f" in run {run_id}" if run_id else ""))
        return 0
    out_dir = BUILD_DIR / "recheck"
    out_dir.mkdir(parents=True, exist_ok=True)
    tally = {"fuzz": 0, "smt": 0, "proved": 0, "tested-only": 0, "other": 0}
    for row in rows:
        spec = load_spec(row["function"])
        path = out_dir / f"attempt{row['id']}_{spec.name}.s"
        path.write_text(row["asm"])
        v = verify(spec, path, cfg)
        smt = v.smt
        store.log_recheck(row["id"], v.status, v.verdict, smt.verdict if smt else None,
                          smt.reason if smt else None, v.message)
        key = {"fuzz_failed": "fuzz", "smt_failed": "smt"}.get(v.status) or (v.verdict if v.passed else "other")
        tally[key] += 1
        print(f"  attempt {row['id']:>4} run {row['run_id']:>3} round {row['round']} {spec.name:<16} "
              f"{v.status:<12} {v.verdict:<11} {v.message.splitlines()[0][:80]}", flush=True)
    store.close()
    n = len(rows)
    print(f"\n{n} attempt(s) passed the fixed tests. Checked again:")
    print(f"  wrong, caught by fuzzing            {tally['fuzz']:>4}")
    print(f"  wrong, caught by SMT after fuzzing  {tally['smt']:>4}")
    print(f"  proved equal by Z3                  {tally['proved']:>4}")
    print(f"  tested only (no proof either way)   {tally['tested-only']:>4}")
    if tally["other"]:
        print(f"  other failures (see above)          {tally['other']:>4}")
    print(f"false passes: {tally['fuzz'] + tally['smt']} of {n} "
          f"({100 * (tally['fuzz'] + tally['smt']) / n:.0f}%) passed the fixed tests but are wrong")
    return 0


def load_script(rel_path: str, name: str):
    """Import a script from the repo's analysis/ or experiments/ folder (SPEC.md layout, not packaged)."""
    import importlib.util

    from armtune import REPO_ROOT

    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look their module up here
    spec.loader.exec_module(module)
    return module


def scan_cmd(path: str, config_path: str | None) -> int:
    from armtune.project import scan, workspace

    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    project = Path(path)
    if not project.exists():
        print(f"no such file or folder: {project}", file=sys.stderr)
        return 2
    found = scan(project, cfg, lambda s: print(s, flush=True))
    _print_found(found)
    print(f"\nspecs and extracted sources: {workspace(project)}")
    return 0


def _print_found(found) -> None:
    ready = [f for f in found if f.ready]
    ub = [f for f in found if f.ub]
    skipped = [f for f in found if f.reason]
    print(f"\n{len(found)} function(s): {len(ready)} ready, {len(ub)} need input ranges, {len(skipped)} skipped")
    for f in ready:
        print(f"  ready     {f.name:<22} {f.file.name}:{f.line}  ({f.spec.category})")
    for f in ub:
        print(f"  ranges    {f.name:<22} {f.file.name}:{f.line}  {f.ub}")
    for f in skipped:
        print(f"  skipped   {f.name:<22} {f.file.name}:{f.line}  {f.reason}")


def optimize_cmd(path: str, functions: list[str] | None, model: str | None, rounds: int | None,
                 config_path: str | None) -> int:
    from armtune.llm import get_llm
    from armtune.project import optimize
    from armtune.store import Store

    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    project = Path(path)
    if not project.exists():
        print(f"no such file or folder: {project}", file=sys.stderr)
        return 2
    try:
        llm = get_llm(model or cfg.model, cfg)
    except (RuntimeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    store = Store()
    try:
        found, proposals = optimize(project, cfg, llm, store, functions, rounds, lambda s: print(s, flush=True))
    finally:
        store.close()
    _print_found(found)
    proposed = [p for p in proposals if p.asm_path]
    print(f"\n{len(proposals)} optimised, {len(proposed)} proposed (proved and faster than clang -O3)")
    for p in proposed:
        print(f"  {p.found.name}: {p.speedup:.2f}x  {p.asm_path}  {p.patch_path}")
    from armtune.project import workspace

    print(f"report: {workspace(project) / 'report.md'}")
    return 0 if not any(p.error for p in proposals) else 1


def report_cmd(db: str | None, out: str | None) -> int:
    from armtune.store import DEFAULT_DB

    report = load_script("analysis/report.py", "armtune_report")
    db_path = Path(db) if db else DEFAULT_DB
    if not db_path.exists():
        print(f"no database at {db_path}", file=sys.stderr)
        return 2
    out_dir = Path(out) if out else report.REPORT_DIR
    path = report.make_report(db_path, out_dir, out_dir.parent / "examples")
    print(f"report: {path}")
    for p in sorted(out_dir.glob("*.png")):
        print(f"chart:  {p}")
    return 0


def run_cmd(name: str, model: str | None, rounds: int | None, single_shot: bool,
            config_path: str | None, target: str | None = None) -> int:
    from armtune.agent import RoundResult, run_agent
    from armtune.llm import get_llm
    from armtune.store import Store

    check_host()
    cfg = load_config(config_path) if config_path else load_config()
    if target:
        cfg = cfg.model_copy(update={"target": target})
    spec = load_spec(name)
    max_rounds = 1 if single_shot else (rounds or cfg.max_rounds)
    try:
        llm = get_llm(model or cfg.model, cfg)
    except (RuntimeError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"armtune run {spec.name} with {llm.model}, writing {'C' if cfg.target == 'c' else 'assembly'}, "
          f"up to {max_rounds} round(s)")

    def show(r: RoundResult) -> None:
        tok = f"{r.reply.input_tokens + r.reply.cache_read_tokens + r.reply.cache_write_tokens}in/{r.reply.output_tokens}out"
        cost = f" ${r.reply.cost_usd:.4f}" if r.reply.cost_usd is not None else ""
        if r.status == "passed":
            what = f"verified ({r.verdict}), {r.speedup:.2f}x vs clang -O3" + ("  (new best)" if r.improved else "")
        else:
            what = f"{r.status}: {r.message.splitlines()[0][:150] if r.message else ''}"
        fb = "  [fallback model answered]" if r.reply.fallback_used else ""
        print(f"  round {r.round}: {what}   [{tok}{cost}, {r.reply.seconds:.0f}s]{fb}")

    import anthropic

    store = Store()
    try:
        res = run_agent(spec, llm, cfg, store, max_rounds, on_round=show)
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as e:
        print(f"error: the API rejected the credentials ({e.status_code}). Check ANTHROPIC_API_KEY in .env.",
              file=sys.stderr)
        return 2
    except TypeError as e:
        if "authentication" not in str(e):
            raise
        print("error: no Anthropic credentials found. Put ANTHROPIC_API_KEY=... in .env (see .env.example).",
              file=sys.stderr)
        return 2
    except anthropic.APIConnectionError as e:
        print(f"error: could not reach the Anthropic API: {e}", file=sys.stderr)
        return 2
    except Exception as e:
        # Provider errors from optional SDKs (Gemini, OpenAI) without importing them here.
        if type(e).__module__.split(".")[0] not in ("google", "openai"):
            raise
        code = getattr(e, "code", None) or getattr(e, "status_code", None)
        print(f"error: {type(e).__name__} from the model API ({code}): {str(e)[:400]}", file=sys.stderr)
        return 2
    finally:
        store.close()
    cost = f", ${res.cost_usd:.4f}" if res.cost_usd is not None else ""
    print(f"\nrun {res.run_id} logged to {store.path} ({len(res.rounds)} rounds{cost})")
    if res.outcome == "no_verified":
        print(f"FAILED: no candidate passed verification in {len(res.rounds)} round(s).")
        return 1
    verdict = "faster than" if res.outcome == "faster" else "verified but not faster than"
    print(f"{verdict.upper()} clang -O3: {res.best_speedup:.2f}x (round {res.best_round})")
    print(f"best verified assembly: {res.best_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="armtune")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("bench", help="build and check benchmark functions")
    b.add_argument("--baseline", action="store_true", help="build clang baselines and run spec tests")
    b.add_argument("--candidate", help="verify this .s (or .c rewrite, compiled with clang -O3), then time it against clang -O3")
    b.add_argument("--latency", action="store_true",
                   help="time chained calls (each waits for the last) instead of independent ones")
    b.add_argument("--config", help="config YAML (default: configs/default.yaml)")
    b.add_argument("names", nargs="*", help="functions to bench (default: all)")

    v = sub.add_parser("verify", help="check a candidate .s (or a .c rewrite, compiled with clang -O3 first): "
                                      "fixed tests, fuzzing, Z3 proof")
    v.add_argument("name")
    v.add_argument("candidate")
    v.add_argument("--config")

    ex = sub.add_parser("exhaust", help="verify a candidate, then compare it with the original on every input in "
                                        "range (a complete proof when the input space is small)")
    ex.add_argument("name")
    ex.add_argument("candidate")
    ex.add_argument("--timeout", type=float, default=3600, help="seconds per pass (default 3600)")
    ex.add_argument("--config")

    r = sub.add_parser("run", help="run the agent on one function")
    r.add_argument("name")
    r.add_argument("--model", help="model to use (default from config), e.g. claude-opus-5-5 or openai:<model>")
    r.add_argument("--rounds", type=int, help="max rounds (default from config)")
    r.add_argument("--single-shot", action="store_true", help="one attempt, no feedback (rounds = 1)")
    r.add_argument("--target", choices=["asm", "c"],
                   help="what the model writes: asm, or a C rewrite compiled with clang -O3 (default from config)")
    r.add_argument("--config")
    pr = sub.add_parser("prove", help="Z3: prove clang's -O2/-O3 output equal to the original (lifter check)")
    pr.add_argument("names", nargs="*", help="functions (default: all)")
    pr.add_argument("--opt", action="append", help="optimisation level to prove, repeatable (default: O2, O3)")
    pr.add_argument("--timeout", type=float, help="seconds per proof (default: smt_timeout_seconds)")
    pr.add_argument("--config")

    rc = sub.add_parser("recheck", help="re-check logged tests-passed attempts with fuzzing + SMT; count false passes")
    rc.add_argument("--run", type=int, help="only this run id")
    rc.add_argument("--config")
    sc = sub.add_parser("scan", help="find the functions in a C project ArmTune can optimise; write their specs")
    sc.add_argument("path", help="a .c file or a project folder")
    sc.add_argument("--config")

    op = sub.add_parser("optimize", help="optimise a C project's functions; propose only proved, faster assembly")
    op.add_argument("path", help="a .c file or a project folder")
    op.add_argument("--function", action="append", help="only this function (repeatable)")
    op.add_argument("--model", help="model to use (default from config)")
    op.add_argument("--rounds", type=int, help="max rounds per function (default from config)")
    op.add_argument("--config")

    rp = sub.add_parser("report", help="regenerate every chart and table from the database")
    rp.add_argument("--db", help="SQLite database (default: results/armtune.db)")
    rp.add_argument("--out", help="output folder (default: results/report)")

    args = p.parse_args(argv)
    if args.cmd == "bench":
        if args.baseline:
            return bench_baseline(args.names, args.config)
        return bench_timing(args.names, args.candidate, args.config, args.latency)
    if args.cmd == "verify":
        return verify_cmd(args.name, args.candidate, args.config)
    if args.cmd == "exhaust":
        return exhaust_cmd(args.name, args.candidate, args.timeout, args.config)
    if args.cmd == "scan":
        return scan_cmd(args.path, args.config)
    if args.cmd == "optimize":
        return optimize_cmd(args.path, args.function, args.model, args.rounds, args.config)
    if args.cmd == "report":
        return report_cmd(args.db, args.out)
    if args.cmd == "prove":
        return prove_cmd(args.names, args.opt, args.timeout, args.config)
    if args.cmd == "recheck":
        return recheck_cmd(args.run, args.config)
    if args.cmd == "run":
        return run_cmd(args.name, args.model, args.rounds, args.single_shot, args.config, args.target)
    print(f"`armtune {args.cmd}` is not implemented yet.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
