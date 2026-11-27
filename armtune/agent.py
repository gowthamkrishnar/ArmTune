"""The multi-round loop: generate -> assemble -> tests -> fuzz -> time, with feedback.

A candidate only becomes "best" after it passes verification and is timed against
clang -O3 in the same harness process. Every round is logged to SQLite.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from armtune import RESULTS_DIR
from armtune.bench import compare_to_baseline
from armtune.build import BUILD_DIR, build_baselines
from armtune.llm import LLM, LLMReply, SYSTEM_PROMPT, SYSTEM_PROMPT_C, extract_asm, extract_c, initial_prompt
from armtune.spec import Config, FunctionSpec
from armtune.store import Store
from armtune.verify import VerifyResult, verify, verify_c

BEST_DIR = RESULTS_DIR / "best"


@dataclass
class RoundResult:
    round: int
    status: str  # passed | no_assembly | rejected | compile_error | assemble_error | test_failed | fuzz_failed | smt_failed
    #              | timing_failed (verified, but the timing harness timed out or failed)
    message: str
    feedback: str
    speedup: float | None = None
    baseline_ns: float | None = None
    candidate_ns: float | None = None
    improved: bool = False
    reply: LLMReply | None = None
    verdict: str = "failed"  # proved | tested-only | failed
    smt_verdict: str | None = None
    smt_detail: str | None = None


@dataclass
class RunResult:
    run_id: int
    function: str
    model: str
    rounds: list[RoundResult] = field(default_factory=list)
    best_round: int | None = None
    best_speedup: float | None = None
    best_path: Path | None = None
    outcome: str = "no_verified"  # faster | verified_not_faster | no_verified
    stopped_by: str | None = None  # a model API error that ended the run after a verified round

    @property
    def cost_usd(self) -> float | None:
        costs = [r.reply.cost_usd for r in self.rounds if r.reply]
        return None if any(c is None for c in costs) else sum(costs)


def _feedback(v: VerifyResult, target: str = "asm") -> str:
    text = _feedback_asm(v)
    if target == "c":
        text = text.replace("the complete corrected assembly", "the complete corrected C file")
        text = text.replace("the complete assembly", "the complete C file")
    return text


def _feedback_asm(v: VerifyResult) -> str:
    if v.status == "compile_error":
        return (f"The C failed to compile with clang -O3:\n```\n{v.message}\n```\n"
                "Fix it and return the complete corrected C file.")
    if v.status == "assemble_error":
        return (f"The assembly failed to build:\n```\n{v.message}\n```\n"
                "Fix it and return the complete corrected assembly.")
    if v.status == "rejected":
        return f"Rejected: {v.message}. Return a corrected, self-contained version."
    if v.status == "smt_failed":
        return (f"Your version passes the tests, but a Z3 proof shows it is wrong: {v.message}. "
                "Fix it and return the complete assembly.")
    if v.counterexample is not None and v.counterexample.kind != "mismatch":
        return (f"Your version {'crashed' if v.counterexample.kind == 'crash' else 'did not finish (infinite loop?)'} "
                f"on this input: {v.counterexample}. Fix the bug and return the complete assembly.")
    return (f"Wrong result on this input: {v.message}. "
            "Find the bug, fix it, and return the complete assembly.")


def _timing_feedback(speedup: float, base_ns: float, cand_ns: float, is_best: bool) -> str:
    pct = abs(speedup - 1) * 100
    timing = f"{cand_ns:.3f} ns/call vs clang -O3 {base_ns:.3f} ns/call"
    if speedup >= 1:
        how_much = f"{speedup:.2f}x as fast as" if speedup >= 1.5 else f"{pct:.1f}% faster than"
        msg = f"Correct, and {how_much} clang -O3 ({timing})."
        if not is_best:
            msg += " It is not faster than your best version so far."
        return msg + " Can you make it faster still? If you cannot improve it, return your best version unchanged."
    return (f"Correct, but {pct:.1f}% slower than clang -O3 ({timing}). "
            "Make it faster than clang -O3.")


def run_agent(spec: FunctionSpec, llm: LLM, cfg: Config, store: Store, max_rounds: int | None = None,
              experiment: str | None = None, on_round: Callable[[RoundResult], None] | None = None) -> RunResult:
    rounds = max_rounds or cfg.max_rounds
    run_id = store.start_run(spec.name, spec.category, llm.model, rounds, cfg.model_dump(), experiment)
    result = RunResult(run_id, spec.name, llm.model)
    try:
        _loop(spec, llm, cfg, store, rounds, result, on_round)
    except Exception as e:
        store.finish_run(run_id, outcome="error", error=f"{type(e).__name__}: {e}",
                         rounds_used=len(result.rounds), **_totals(result))
        raise
    store.finish_run(run_id, outcome=result.outcome, best_round=result.best_round,
                     best_speedup=result.best_speedup,
                     best_asm=result.best_path.read_text() if result.best_path else None,
                     rounds_used=len(result.rounds), error=result.stopped_by, **_totals(result))
    return result


def _totals(result: RunResult) -> dict:
    replies = [r.reply for r in result.rounds if r.reply]
    return dict(input_tokens=sum(r.input_tokens + r.cache_read_tokens + r.cache_write_tokens for r in replies),
                output_tokens=sum(r.output_tokens for r in replies), cost_usd=result.cost_usd)


def _loop(spec: FunctionSpec, llm: LLM, cfg: Config, store: Store, rounds: int, result: RunResult,
          on_round: Callable[[RoundResult], None] | None) -> None:
    baseline = spec.baseline_asm("O3")
    if not baseline.exists():
        build_baselines(spec.name, spec.c_source(), ["O3"], cfg.clang, baseline.parent)
    c_mode = cfg.target == "c"
    chat = llm.new_chat(SYSTEM_PROMPT_C if c_mode else SYSTEM_PROMPT)
    message = initial_prompt(spec, baseline.read_text(), cfg.target)
    cand_dir = BUILD_DIR / "candidates"
    cand_dir.mkdir(parents=True, exist_ok=True)
    best_src: str | None = None  # the model's best verified source (.s, or .c in C mode)
    no_gain = 0

    for k in range(1, rounds + 1):
        try:
            reply = chat.send(message)
        except Exception as e:
            # Quota or overload mid-run: keep the verified rounds already done rather than losing them.
            if best_src is None:
                raise
            result.stopped_by = f"{type(e).__name__}: {str(e)[:300]}"
            break
        src = extract_c(reply.text) if c_mode else extract_asm(reply.text)
        if src is None:
            fence, what = ("c", "C file") if c_mode else ("asm", "assembly")
            r = RoundResult(k, "no_assembly", f"no {what} in reply (stop_reason={reply.stop_reason})",
                            f"Your reply did not contain an ```{fence} code block. Return only the complete "
                            f"{what} in one ```{fence} block.", reply=reply)
            v = None
        else:
            path = cand_dir / f"run{result.run_id}_{spec.name}_r{k}.{'c' if c_mode else 's'}"
            path.write_text(src)
            v = verify_c(spec, path, cfg)[0] if c_mode else verify(spec, path, cfg)
            if not v.passed:
                r = RoundResult(k, v.status, v.message, _feedback(v, cfg.target), reply=reply)
            else:
                try:
                    c = compare_to_baseline(spec, v.candidate_dylib, cfg)
                except (subprocess.TimeoutExpired, RuntimeError) as e:
                    # Verified but untimeable (far too slow, or the harness failed): a round, not a crashed run.
                    why = "timed out" if isinstance(e, subprocess.TimeoutExpired) else str(e)[:300]
                    r = RoundResult(k, "timing_failed", f"verified, but timing failed: {why}",
                                    "Correct, but far too slow to time against clang -O3 (the timing run "
                                    f"{why}). Make it much faster.", reply=reply)
                else:
                    improved = result.best_speedup is None or c.speedup > result.best_speedup * (1 + cfg.min_gain)
                    if improved:
                        result.best_round, result.best_speedup, best_src = k, c.speedup, src
                    r = RoundResult(k, "passed", v.message,
                                    _timing_feedback(c.speedup, c.baseline.median_ns, c.candidate.median_ns, improved),
                                    c.speedup, c.baseline.median_ns, c.candidate.median_ns, improved, reply)
            r.verdict = v.verdict
            if v.smt is not None:
                r.smt_verdict, r.smt_detail = v.smt.verdict, v.smt.reason

        store.log_attempt(
            result.run_id, k, r.status, message=r.message, feedback=r.feedback, speedup=r.speedup,
            baseline_ns=r.baseline_ns, candidate_ns=r.candidate_ns,
            tests_checked=v.tests_checked if v else None, fuzz_checked=v.fuzz_checked if v else None,
            verdict=r.verdict, smt_verdict=r.smt_verdict, smt_detail=r.smt_detail,
            asm=src, response_text=reply.text, served_model=reply.model, fallback_used=int(reply.fallback_used),
            stop_reason=reply.stop_reason, input_tokens=reply.input_tokens, output_tokens=reply.output_tokens,
            cache_read_tokens=reply.cache_read_tokens, cache_write_tokens=reply.cache_write_tokens,
            cost_usd=reply.cost_usd, llm_seconds=reply.seconds)
        result.rounds.append(r)
        if on_round:
            on_round(r)

        # Patience only counts once there is a verified candidate to improve on.
        if result.best_speedup is not None:
            no_gain = 0 if r.improved else no_gain + 1
            if no_gain >= cfg.patience:
                break
        message = r.feedback

    if best_src is not None:
        BEST_DIR.mkdir(parents=True, exist_ok=True)
        model_tag = llm.model.replace(":", "_").replace("/", "_")
        result.best_path = BEST_DIR / f"{spec.name}.{model_tag}.run{result.run_id}.{'c' if c_mode else 's'}"
        result.best_path.write_text(best_src)
        result.outcome = "faster" if result.best_speedup > 1 + cfg.min_gain else "verified_not_faster"
