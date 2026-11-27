"""Run the agent loop one round at a time, with the Claude Code session as the model.

    python results/claude/session_driver.py system            # print SYSTEM_PROMPT
    python results/claude/session_driver.py start FN          # start a run, print the first prompt
    python results/claude/session_driver.py round FN          # check replies/FN_r<k>.md, print feedback

Add `--target c` to any command for C mode: the model writes C, which is linted, compiled with
clang -O3 and the compiled assembly verified (`verify_c`). C-mode runs keep their own replies,
state, best versions and database under results/claude_c/.

Mirrors armtune.agent._loop (same verify, timing, feedback and stopping rule); see PROTOCOL.md.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from armtune.agent import _feedback, _timing_feedback
from armtune.bench import compare_to_baseline
from armtune.build import BUILD_DIR, build_baselines
from armtune.llm import SYSTEM_PROMPT, SYSTEM_PROMPT_C, extract_asm, extract_c, initial_prompt
from armtune.spec import load_config, load_spec
from armtune.store import Store
from armtune.verify import verify, verify_c

HERE = Path(__file__).resolve().parent
MODEL = "claude-opus-5-5-session"
TARGET = "c" if "--target" in sys.argv and sys.argv[sys.argv.index("--target") + 1] == "c" else "asm"
C_MODE = TARGET == "c"
OUT = HERE.parent / "claude_c" if C_MODE else HERE
EXPERIMENT = "session/loop-c" if C_MODE else "session/loop"
EXT = "c" if C_MODE else "s"
REPLIES, STATE, BEST, DB = OUT / "replies", OUT / "state", OUT / "best", OUT / "session.db"


def _config():
    return load_config().model_copy(update={"target": TARGET})


def _state_path(fn: str) -> Path:
    return STATE / f"{fn}.json"


def start(fn: str) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    REPLIES.mkdir(parents=True, exist_ok=True)
    if _state_path(fn).exists():
        sys.exit(f"{fn} already started; use `round`")
    spec, cfg = load_spec(fn), _config()
    baseline = spec.baseline_asm("O3")
    if not baseline.exists():
        build_baselines(spec.name, spec.c_source(), ["O3"], cfg.clang, baseline.parent)
    store = Store(DB)
    run_id = store.start_run(spec.name, spec.category, MODEL, cfg.max_rounds, cfg.model_dump(), EXPERIMENT)
    state = dict(run_id=run_id, round=0, best_round=None, best_speedup=None, best_asm=None,
                 no_gain=0, done=False, hashes={}, rounds=[])
    _state_path(fn).write_text(json.dumps(state, indent=1))
    print(initial_prompt(spec, baseline.read_text(), TARGET))


def round_(fn: str) -> None:
    state = json.loads(_state_path(fn).read_text())
    if state["done"]:
        sys.exit(f"{fn} is finished")
    spec, cfg = load_spec(fn), _config()
    store = Store(DB)
    k = state["round"] + 1
    reply_path = REPLIES / f"{fn}_r{k}.md"
    text = reply_path.read_text()
    state["hashes"][str(k)] = hashlib.sha256(text.encode()).hexdigest()

    asm = extract_c(text) if C_MODE else extract_asm(text)  # the model's source, C or assembly
    v = None
    speedup = base_ns = cand_ns = None
    improved = False
    verdict, smt_verdict, smt_detail = "failed", None, None
    if asm is None:
        fence, what = ("c", "C file") if C_MODE else ("asm", "assembly")
        status, message = "no_assembly", f"no {what} in reply"
        feedback = (f"Your reply did not contain an ```{fence} code block. Return only the complete "
                    f"{what} in one ```{fence} block.")
    else:
        cand_dir = BUILD_DIR / "candidates"
        cand_dir.mkdir(parents=True, exist_ok=True)
        path = cand_dir / f"session{state['run_id']}_{fn}_r{k}.{EXT}"
        path.write_text(asm)
        v = verify_c(spec, path, cfg)[0] if C_MODE else verify(spec, path, cfg)
        verdict = v.verdict
        if v.smt is not None:
            smt_verdict, smt_detail = v.smt.verdict, v.smt.reason
        if not v.passed:
            status, message, feedback = v.status, v.message, _feedback(v, TARGET)
        else:
            try:
                c = compare_to_baseline(spec, v.candidate_dylib, cfg)
            except (subprocess.TimeoutExpired, RuntimeError) as e:
                why = "timed out" if isinstance(e, subprocess.TimeoutExpired) else str(e)[:300]
                status, message = "timing_failed", f"verified, but timing failed: {why}"
                feedback = ("Correct, but far too slow to time against clang -O3 (the timing run "
                            f"{why}). Make it much faster.")
            else:
                speedup, base_ns, cand_ns = c.speedup, c.baseline.median_ns, c.candidate.median_ns
                best = state["best_speedup"]
                improved = best is None or speedup > best * (1 + cfg.min_gain)
                if improved:
                    state.update(best_round=k, best_speedup=speedup, best_asm=asm)
                status, message = "passed", v.message
                feedback = _timing_feedback(speedup, base_ns, cand_ns, improved)

    store.log_attempt(state["run_id"], k, status, message=message, feedback=feedback, speedup=speedup,
                      baseline_ns=base_ns, candidate_ns=cand_ns,
                      tests_checked=v.tests_checked if v else None, fuzz_checked=v.fuzz_checked if v else None,
                      verdict=verdict, smt_verdict=smt_verdict, smt_detail=smt_detail, asm=asm,
                      response_text=text, served_model=MODEL, fallback_used=0)
    state["round"] = k
    state["rounds"].append(dict(round=k, status=status, verdict=verdict, speedup=speedup))

    if state["best_speedup"] is not None:
        state["no_gain"] = 0 if improved else state["no_gain"] + 1
    stop = k >= cfg.max_rounds or (state["best_speedup"] is not None and state["no_gain"] >= cfg.patience)

    print(f"round {k}: {status}, verdict {verdict}" + (f", {speedup:.2f}x clang -O3" if speedup else ""))
    print(f"  {message}")
    if stop:
        state["done"] = True
        best = state["best_speedup"]
        outcome = "no_verified" if best is None else ("faster" if best > 1 + cfg.min_gain else "verified_not_faster")
        if state["best_asm"]:
            BEST.mkdir(parents=True, exist_ok=True)
            (BEST / f"{fn}.{EXT}").write_text(state["best_asm"])
        store.finish_run(state["run_id"], outcome=outcome, best_round=state["best_round"], best_speedup=best,
                         best_asm=state["best_asm"], rounds_used=k, input_tokens=0, output_tokens=0)
        print(f"STOP: {outcome}" + (f", best {best:.2f}x (round {state['best_round']})" if best else ""))
    else:
        print(f"FEEDBACK for round {k + 1}:\n{feedback}")
    _state_path(fn).write_text(json.dumps(state, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "system":
        print(SYSTEM_PROMPT_C if C_MODE else SYSTEM_PROMPT)
    elif cmd == "start":
        start(sys.argv[2])
    else:
        round_(sys.argv[2])
