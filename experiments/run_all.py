"""Run every experiment in configs/experiments.yaml (SPEC.md, "Experiments and outputs").

Each (experiment, arm, function, repeat) is one agent run, tagged in the runs table as
`experiment/arm#repeat`. Finished runs are skipped, so an interrupted sweep picks up where
it stopped. This is the expensive step: every run makes LLM calls and verifies and times
each candidate locally. Start with --dry-run to see the plan.

    .venv/bin/python experiments/run_all.py --dry-run
    .venv/bin/python experiments/run_all.py --only feedback --functions popcount gcd
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

import yaml
from pydantic import BaseModel

from armtune import REPO_ROOT
from armtune.spec import Config, load_all_specs, load_config, load_spec

PLAN_PATH = REPO_ROOT / "configs" / "experiments.yaml"


class Experiment(BaseModel):
    arms: dict[str, dict]
    checkpoints: list[int] | None = None


class Plan(BaseModel):
    functions: list[str] | Literal["all"] = "all"
    repeats: int = 1
    model: str | None = None
    experiments: dict[str, Experiment]


@dataclass(frozen=True)
class Job:
    experiment: str
    arm: str
    function: str
    repeat: int
    overrides: tuple[tuple[str, object], ...]

    @property
    def tag(self) -> str:
        return f"{self.experiment}/{self.arm}#{self.repeat}"

    def config(self, base: Config, default_model: str | None) -> Config:
        upd = dict(self.overrides)
        upd["model"] = upd.get("model") or default_model or base.model
        return base.model_copy(update=upd)


def load_plan(path: Path = PLAN_PATH) -> Plan:
    return Plan.model_validate(yaml.safe_load(Path(path).read_text()))


def make_jobs(plan: Plan, only: list[str] | None = None, functions: list[str] | None = None) -> list[Job]:
    names = functions or ([s.name for s in load_all_specs()] if plan.functions == "all" else plan.functions)
    unknown = set(only or []) - set(plan.experiments)
    if unknown:
        raise ValueError(f"unknown experiment(s): {', '.join(sorted(unknown))}")
    jobs = []
    for exp_name, exp in plan.experiments.items():
        if only and exp_name not in only:
            continue
        for arm, overrides in exp.arms.items():
            bad = set(overrides) - set(Config.model_fields)
            if bad:
                raise ValueError(f"{exp_name}/{arm}: not config fields: {', '.join(sorted(bad))}")
            for fn in names:
                for rep in range(1, plan.repeats + 1):
                    jobs.append(Job(exp_name, arm, fn, rep, tuple(sorted(overrides.items()))))
    return jobs


def finished(store) -> set[tuple[str, str]]:
    """(tag, function) of runs that completed (an error or an interrupted run is retried)."""
    rows = store.db.execute("SELECT experiment, function FROM runs WHERE experiment IS NOT NULL"
                            " AND outcome IS NOT NULL AND outcome != 'error'").fetchall()
    return {(r["experiment"], r["function"]) for r in rows}


def run_jobs(jobs: list[Job], plan: Plan, base: Config, store, make_llm: Callable | None = None,
             log: Callable[[str], None] = print) -> dict[str, int]:
    from armtune.agent import run_agent
    from armtune.llm import get_llm

    make_llm = make_llm or get_llm
    done = finished(store)
    tally = {"skipped": 0, "ran": 0, "errors": 0}
    consecutive_errors = 0
    for i, job in enumerate(jobs, 1):
        if (job.tag, job.function) in done:
            tally["skipped"] += 1
            continue
        cfg = job.config(base, plan.model)
        spec = load_spec(job.function)
        log(f"[{i}/{len(jobs)}] {job.tag} {job.function} ({cfg.model}, up to {cfg.max_rounds} rounds)")
        try:
            res = run_agent(spec, make_llm(cfg.model, cfg), cfg, store, cfg.max_rounds, experiment=job.tag)
        except KeyboardInterrupt:
            raise
        except Exception as e:  # logged as an error run by run_agent; keep going
            tally["errors"] += 1
            consecutive_errors += 1
            log(f"    error: {type(e).__name__}: {str(e)[:200]}")
            if consecutive_errors >= 3:
                log("three errors in a row (credentials? quota?): stopping. Rerun to resume.")
                break
            continue
        consecutive_errors = 0
        tally["ran"] += 1
        speed = f", {res.best_speedup:.2f}x" if res.best_speedup else ""
        log(f"    {res.outcome}{speed}, {len(res.rounds)} round(s)")
    return tally


def describe(jobs: list[Job], plan: Plan, base: Config, done: set[tuple[str, str]]) -> str:
    todo = [j for j in jobs if (j.tag, j.function) not in done]
    by_arm: dict[str, list[Job]] = {}
    for j in todo:
        by_arm.setdefault(f"{j.experiment}/{j.arm}", []).append(j)
    lines = [f"{len(jobs)} runs planned, {len(jobs) - len(todo)} already done, {len(todo)} to run"]
    max_calls = 0
    for arm, js in by_arm.items():
        cfg = js[0].config(base, plan.model)
        max_calls += len(js) * cfg.max_rounds
        lines.append(f"  {arm:<32} {len(js):>4} runs  {cfg.model:<20} up to {cfg.max_rounds} rounds")
    lines.append(f"at most {max_calls} LLM calls, each followed by local verification and timing")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    from armtune.build import check_host
    from armtune.store import Store

    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--plan", default=str(PLAN_PATH), help="experiments YAML")
    p.add_argument("--config", help="base config YAML (default: configs/default.yaml)")
    p.add_argument("--only", nargs="+", help="experiment names to run")
    p.add_argument("--functions", nargs="+", help="limit to these functions")
    p.add_argument("--dry-run", action="store_true", help="print the plan and exit")
    args = p.parse_args(argv)

    plan = load_plan(Path(args.plan))
    base = load_config(args.config) if args.config else load_config()
    jobs = make_jobs(plan, args.only, args.functions)
    store = Store()
    try:
        print(describe(jobs, plan, base, finished(store)))
        if args.dry_run:
            return 0
        check_host()
        tally = run_jobs(jobs, plan, base, store)
    finally:
        store.close()
    print(f"\n{tally['ran']} run(s), {tally['skipped']} skipped (already done), {tally['errors']} error(s)."
          " Next: `armtune report`.")
    return 1 if tally["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
