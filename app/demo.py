"""Streamlit demo: pick a function, watch the agent's rounds, check your own assembly.

    make demo            (or: .venv/bin/streamlit run app/demo.py)

Three tabs:
  Run the agent      a benchmark function's C and clang -O3 output, then the agent's
                     rounds as they finish: verdict, speedup, the assembly
  Check assembly     paste a .s file: assemble, tests, fuzzing, Z3 proof, timing
  Results            every logged run, and the report charts if `armtune report` made them

The helpers below the Streamlit code import nothing from Streamlit, so the tests can
use them without it.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from armtune import RESULTS_DIR
from armtune.build import BUILD_DIR, build_baselines
from armtune.spec import Config, FunctionSpec, load_all_specs, load_config

REPORT_DIR = RESULTS_DIR / "report"


# ----------------------------------------------------------------------------- helpers

def functions_by_category() -> dict[str, list[FunctionSpec]]:
    out: dict[str, list[FunctionSpec]] = {}
    for s in load_all_specs():
        out.setdefault(s.category, []).append(s)
    return out


def clang_o3(spec: FunctionSpec, cfg: Config) -> str:
    path = spec.baseline_asm("O3")
    if not path.exists():
        build_baselines(spec.name, spec.c_source(), ["O3"], cfg.clang, path.parent)
    return path.read_text()


def readable_asm(asm: str) -> str:
    """Instructions and labels only: assembler directives and comments are noise in a demo."""
    lines = []
    for line in asm.splitlines():
        code = line.split(";")[0].split("//")[0].rstrip()
        if code.strip() and not code.strip().startswith("."):
            lines.append(code)
    return "\n".join(lines)


@dataclass
class CheckOutcome:
    status: str
    verdict: str  # proved | tested-only | failed
    message: str
    speedup: float | None = None
    candidate_ns: float | None = None
    baseline_ns: float | None = None


def check_assembly(spec: FunctionSpec, asm: str, cfg: Config, time_it: bool = True) -> CheckOutcome:
    """verify() a pasted candidate (in a child process, as always), then time it if it passed."""
    from armtune.bench import compare_to_baseline
    from armtune.verify import verify

    digest = hashlib.sha256(asm.encode()).hexdigest()[:12]
    path = BUILD_DIR / "demo" / f"{spec.name}.{digest}.s"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(asm if asm.endswith("\n") else asm + "\n")
    v = verify(spec, path, cfg)
    out = CheckOutcome(v.status, v.verdict, v.message)
    if v.passed and time_it:
        c = compare_to_baseline(spec, v.candidate_dylib, cfg)
        out.speedup, out.candidate_ns, out.baseline_ns = c.speedup, c.candidate.median_ns, c.baseline.median_ns
    return out


def logged_runs(db: Path) -> list[dict]:
    if not db.exists():
        return []
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute(
        "SELECT id, function, category, model, experiment, outcome, best_speedup, rounds_used,"
        " input_tokens + output_tokens AS tokens, started_at FROM runs ORDER BY id DESC")]
    con.close()
    return rows


STATUS_WORDS = {
    "passed": "verified", "assemble_error": "did not assemble", "rejected": "rejected before running",
    "test_failed": "failed the fixed tests", "fuzz_failed": "failed fuzzing", "smt_failed": "failed the Z3 proof",
    "no_assembly": "no assembly in the reply",
}


def describe_round(status: str, verdict: str, speedup: float | None) -> str:
    words = STATUS_WORDS.get(status, status)
    if status == "passed" and speedup is not None:
        return f"{words} ({verdict}), {speedup:.2f}x vs clang -O3"
    return words


# ----------------------------------------------------------------------------- the app

def main() -> None:
    import streamlit as st

    st.set_page_config(page_title="ArmTune", layout="wide")
    st.title("ArmTune")
    st.caption("An LLM writes ARM64 assembly to beat clang -O3. Nothing counts until it is verified.")

    cfg = load_config()
    groups = functions_by_category()
    names = [s.name for cat in groups.values() for s in cat]
    specs = {s.name: s for cat in groups.values() for s in cat}

    run_tab, check_tab, results_tab = st.tabs(["Run the agent", "Check assembly", "Results"])

    with run_tab:
        left, right = st.columns([1, 2])
        with left:
            name = st.selectbox("Function", names, index=names.index("popcount") if "popcount" in names else 0)
            model = st.text_input("Model", cfg.model, help="claude-opus-5-5, gemini-3.8-flash, openai:<model>")
            rounds = st.slider("Rounds", 1, 10, cfg.max_rounds)
            go = st.button("Run the agent", type="primary")
        spec = specs[name]
        with right:
            st.markdown(f"**{spec.name}** · {spec.category} · {spec.description}")
            c1, c2 = st.columns(2)
            c1.code(spec.c_source().read_text(), language="c")
            c2.code(readable_asm(clang_o3(spec, cfg)), language="armasm")
        if go:
            _run(st, spec, model, rounds, cfg)

    with check_tab:
        name2 = st.selectbox("Function", names, key="check_fn", index=names.index("popcount") if "popcount" in names else 0)
        asm = st.text_area("Assembly (.s)", height=260, placeholder=f"\t.globl\t_{name2}\n_{name2}:\n\t...\n\tret")
        if st.button("Check it", type="primary", disabled=not asm.strip()):
            with st.spinner("Assembling, testing, fuzzing, proving, timing..."):
                out = check_assembly(specs[name2], asm, cfg)
            if out.status == "passed":
                st.success(f"Verified ({out.verdict}). {out.message}")
                if out.speedup is not None:
                    a, b, c = st.columns(3)
                    a.metric("Speedup vs clang -O3", f"{out.speedup:.2f}x")
                    b.metric("Yours", f"{out.candidate_ns:.3f} ns/call")
                    c.metric("clang -O3", f"{out.baseline_ns:.3f} ns/call")
            else:
                st.error(f"{STATUS_WORDS.get(out.status, out.status).capitalize()}: {out.message}")

    with results_tab:
        rows = logged_runs(RESULTS_DIR / "armtune.db")
        st.subheader(f"Logged runs ({len(rows)})")
        if rows:
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info("No runs logged yet. Run the agent from the first tab, or `armtune run popcount`.")
        charts = sorted(REPORT_DIR.glob("*.png"))
        if charts:
            st.subheader("Report")
            for chart in charts:
                st.image(str(chart))
        else:
            st.info("No charts yet: run `armtune report`.")


def _run(st, spec: FunctionSpec, model: str, rounds: int, cfg: Config) -> None:
    from armtune.agent import RoundResult, run_agent
    from armtune.llm import get_llm
    from armtune.store import Store

    try:
        llm = get_llm(model, cfg)
    except (RuntimeError, ValueError) as e:
        st.error(str(e))
        return
    store = Store()
    status = st.status(f"Running {model} on {spec.name}, up to {rounds} rounds", expanded=True)

    def show(r: RoundResult) -> None:
        line = describe_round(r.status, r.verdict, r.speedup)
        status.write(f"**Round {r.round}:** {line}" + ("  · new best" if r.improved else ""))
        if r.status != "passed" and r.message:
            status.caption(r.message.splitlines()[0][:300])

    try:
        res = run_agent(spec, llm, cfg, store, rounds, on_round=show)
    except Exception as e:  # provider errors: show them, keep the app up
        status.update(label=f"Stopped: {type(e).__name__}", state="error")
        st.error(str(e)[:500])
        return
    finally:
        store.close()
    if res.best_path:
        status.update(label=f"Best: {res.best_speedup:.2f}x vs clang -O3 (round {res.best_round})", state="complete")
        st.code(readable_asm(res.best_path.read_text()), language="armasm")
    else:
        status.update(label="No verified candidate", state="error")


if __name__ == "__main__":
    main()
