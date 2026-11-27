"""Charts and tables from SQLite: one command regenerates everything (`armtune report`).

Reads results/armtune.db and writes results/report/ (report.md, one PNG per chart) and
results/examples/ (the best "agent beat clang" cases, side by side). Nothing is run or
timed here; it only reads what experiments/run_all.py and `armtune run` logged.

Experiments (SPEC.md):
  1 feedback   single-shot vs agent loop: correct-and-faster rate
  2 rounds     correctness and speedup after 1, 3, 5, 10 rounds
  3 checks     share of test-passing outputs that are actually wrong
  4 categories win / tie / loss vs clang -O3 per category
  5 models     speedup and tokens per verified function
"""

from __future__ import annotations

import json
import sqlite3
import statistics
from dataclasses import dataclass, field
from pathlib import Path

from armtune import BENCH_DIR, RESULTS_DIR

REPORT_DIR = RESULTS_DIR / "report"
EXAMPLES_DIR = RESULTS_DIR / "examples"
DEFAULT_MIN_GAIN = 0.02
CATEGORIES = ["arithmetic", "branches", "loops", "arrays", "bits"]
CHECKPOINTS = [1, 3, 5, 10]

# Reference palette (dataviz skill): categorical slots in fixed order, light surface and ink.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
SURFACE, INK, INK_2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"


# ----------------------------------------------------------------------------- data

@dataclass
class Run:
    id: int
    function: str
    category: str
    model: str
    experiment: str | None  # "experiment/arm#repeat"
    outcome: str | None
    best_round: int | None
    best_speedup: float | None
    best_asm: str | None
    input_tokens: int
    output_tokens: int
    cost_usd: float | None
    min_gain: float
    attempts: list[dict] = field(default_factory=list)

    @property
    def exp(self) -> str | None:
        return self.experiment.split("/")[0] if self.experiment else None

    @property
    def arm(self) -> str | None:
        return self.experiment.split("/", 1)[1].split("#")[0] if self.experiment else None

    @property
    def correct(self) -> bool:
        return self.outcome in ("faster", "verified_not_faster")

    @property
    def faster(self) -> bool:
        return self.outcome == "faster"


def load_runs(db: Path) -> list[Run]:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    attempts: dict[int, list[dict]] = {}
    for a in con.execute("SELECT * FROM attempts ORDER BY run_id, round"):
        d = dict(a)
        d.setdefault("verdict", None)  # databases from before Phase 4
        attempts.setdefault(a["run_id"], []).append(d)
    rechecks = _latest_rechecks(con)
    runs = []
    # Benchmark runs only: `armtune optimize` runs on other people's code are reported in their project.
    for r in con.execute("SELECT * FROM runs WHERE outcome IS NOT NULL AND outcome != 'error'"
                         " AND (experiment IS NULL OR experiment NOT LIKE 'optimize:%') ORDER BY id"):
        try:
            min_gain = json.loads(r["config"]).get("min_gain", DEFAULT_MIN_GAIN)
        except (TypeError, ValueError):
            min_gain = DEFAULT_MIN_GAIN
        atts = attempts.get(r["id"], [])
        for a in atts:
            a["recheck"] = rechecks.get(a["id"])
        runs.append(Run(r["id"], r["function"], r["category"], r["model"], r["experiment"], r["outcome"],
                        r["best_round"], r["best_speedup"], r["best_asm"], r["input_tokens"] or 0,
                        r["output_tokens"] or 0, r["cost_usd"], min_gain, atts))
    con.close()
    return runs


def _latest_rechecks(con: sqlite3.Connection) -> dict[int, dict]:
    if not con.execute("SELECT name FROM sqlite_master WHERE name = 'rechecks'").fetchone():
        return {}
    return {r["attempt_id"]: dict(r) for r in con.execute("SELECT * FROM rechecks ORDER BY id")}


def _rate(xs: list[bool]) -> float | None:
    return 100 * sum(xs) / len(xs) if xs else None


def feedback(runs: list[Run]) -> dict[str, dict]:
    """Experiment 1: per arm, how many runs ended correct, and correct and faster.

    Only functions every arm has finished are compared, so an arm cut short (quota, errors)
    does not compare a different set of functions; the rest are listed under "dropped".
    """
    arms = _arms(runs, "feedback")
    fns = [{r.function for r in runs if r.exp == "feedback" and r.arm == a} for a in arms]
    common = set.intersection(*fns) if fns else set()
    out = {}
    for arm, have in zip(arms, fns):
        rs = [r for r in runs if r.exp == "feedback" and r.arm == arm and r.function in common]
        out[arm] = {"runs": len(rs), "correct": _rate([r.correct for r in rs]),
                    "faster": _rate([r.faster for r in rs]), "dropped": sorted(have - common)}
    return out


def rounds(runs: list[Run], checkpoints: list[int] = CHECKPOINTS) -> dict[int, dict]:
    """Experiment 2: the best result within the first k rounds of the no-early-stop runs."""
    rs = [r for r in runs if r.exp == "rounds"]
    out = {}
    for k in checkpoints:
        correct, faster, speedups = [], [], []
        for r in rs:
            passed = [a["speedup"] for a in r.attempts if a["round"] <= k and a["status"] == "passed"]
            best = max(passed) if passed else None
            correct.append(best is not None)
            faster.append(best is not None and best > 1 + r.min_gain)
            if best is not None:
                speedups.append(best)
        out[k] = {"runs": len(rs), "correct": _rate(correct), "faster": _rate(faster),
                  "median_speedup": statistics.median(speedups) if speedups else None}
    return out


def checks(runs: list[Run]) -> dict[str, int]:
    """Experiment 3: of the attempts that passed the fixed tests, how many were wrong, and who caught it.

    An attempt logged before SMT existed counts with its latest `armtune recheck` result.
    """
    n = fuzz = smt = proved = tested_only = 0
    for r in runs:
        for a in r.attempts:
            status, verdict = a["status"], a.get("verdict")
            if a.get("recheck"):
                status, verdict = a["recheck"]["status"], a["recheck"]["verdict"]
            if status not in ("passed", "timing_failed", "fuzz_failed", "smt_failed"):
                continue
            n += 1
            if status == "fuzz_failed":
                fuzz += 1
            elif status == "smt_failed":
                smt += 1
            elif verdict == "proved":  # passed or timing_failed: verified either way
                proved += 1
            else:
                tested_only += 1
    return {"tests_passed": n, "caught_by_fuzz": fuzz, "caught_by_smt": smt, "proved": proved,
            "tested_only": tested_only}


def categories(runs: list[Run]) -> dict[str, dict[str, int]]:
    """Experiment 4: per function, the best agent result vs clang -O3, counted per category.

    Uses the feedback experiment's loop arm when it exists, otherwise every run.
    """
    pool = [r for r in runs if r.exp == "feedback" and r.arm == "loop"] or runs
    best: dict[str, Run] = {}
    for r in pool:
        cur = best.get(r.function)
        if cur is None or (r.best_speedup or 0) > (cur.best_speedup or 0):
            best[r.function] = r
    out = {c: {"win": 0, "tie": 0, "loss": 0, "none": 0} for c in CATEGORIES}
    for r in best.values():
        if not r.correct or r.best_speedup is None:
            key = "none"
        elif r.best_speedup > 1 + r.min_gain:
            key = "win"
        elif r.best_speedup >= 1 - r.min_gain:
            key = "tie"
        else:
            key = "loss"
        out.setdefault(r.category, {"win": 0, "tie": 0, "loss": 0, "none": 0})[key] += 1
    return out


def models(runs: list[Run]) -> dict[str, dict]:
    """Experiment 5: per model, verified functions, speedups, and tokens and cost per verified function."""
    out = {}
    for arm in _arms(runs, "models"):
        rs = [r for r in runs if r.exp == "models" and r.arm == arm]
        ok = [r for r in rs if r.correct]
        tokens = sum(r.input_tokens + r.output_tokens for r in rs)
        costs = [r.cost_usd for r in rs]
        cost = None if any(c is None for c in costs) else sum(costs)
        out[arm] = {
            "runs": len(rs), "verified": len(ok), "faster": sum(r.faster for r in rs),
            "median_speedup": statistics.median([r.best_speedup for r in ok]) if ok else None,
            "tokens_per_verified": tokens / len(ok) if ok else None,
            "cost_per_verified": cost / len(ok) if ok and cost is not None else None,
        }
    return out


def _arms(runs: list[Run], exp: str) -> list[str]:
    seen: list[str] = []
    for r in runs:
        if r.exp == exp and r.arm not in seen:
            seen.append(r.arm)
    return seen


def best_examples(runs: list[Run], n: int = 5) -> list[Run]:
    """The biggest verified wins, one per function; proved ones first."""
    best: dict[str, Run] = {}
    for r in runs:
        if not r.faster or not r.best_asm:
            continue
        cur = best.get(r.function)
        if cur is None or (_proved(r), r.best_speedup) > (_proved(cur), cur.best_speedup):
            best[r.function] = r
    return sorted(best.values(), key=lambda r: (_proved(r), r.best_speedup), reverse=True)[:n]


def _best_attempt(r: Run) -> dict | None:
    return next((a for a in r.attempts if a["round"] == r.best_round), None)


def _proved(r: Run) -> bool:
    a = _best_attempt(r)
    if a is None:
        return False
    if a.get("recheck"):
        return a["recheck"]["verdict"] == "proved"
    return a.get("verdict") == "proved"


# ----------------------------------------------------------------------------- charts

def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
        "text.color": INK, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "legend.frameon": False,
    })
    return plt


def _n(k: int, word: str) -> str:
    return f"{k} {word}" + ("" if k == 1 else "s")


def _bar_labels(ax, bars, fmt: str) -> None:
    for b in bars:
        h = b.get_height()
        if h:
            ax.annotate(fmt.format(h), (b.get_x() + b.get_width() / 2, h), xytext=(0, 3),
                        textcoords="offset points", ha="center", va="bottom", fontsize=9, color=INK_2)


def chart_feedback(data: dict, path: Path) -> None:
    plt = _plt()
    arms = list(data)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    w = 0.36
    xs = range(len(arms))
    for i, (key, label) in enumerate([("correct", "correct"), ("faster", "correct and faster than -O3")]):
        bars = ax.bar([x + (i - 0.5) * w for x in xs], [data[a][key] or 0 for a in arms], w * 0.94,
                      color=SERIES[i], label=label)
        _bar_labels(ax, bars, "{:.0f}%")
    ax.set_xticks(list(xs), [f"{a.replace('_', ' ')}\n({_n(data[a]['runs'], 'run')})" for a in arms])
    ax.set_ylim(0, 112)
    ax.set_ylabel("% of runs")
    ax.grid(axis="x", visible=False)
    ax.set_title("1. Does feedback help?")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2, fontsize=9)
    _save(fig, path)


def chart_rounds(data: dict, path: Path) -> None:
    plt = _plt()
    ks = list(data)
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.6))
    for i, (key, label) in enumerate([("correct", "correct"), ("faster", "correct and faster")]):
        ys = [data[k][key] for k in ks]
        left.plot(ks, ys, color=SERIES[i], linewidth=2, marker="o", markersize=6, label=label)
    left.set_ylim(0, 105)
    left.set_ylabel("% of functions")
    left.set_xlabel("rounds allowed")
    left.set_xticks(ks)
    left.legend(loc="lower right", fontsize=9)
    left.set_title("2. How many rounds are worth it?")
    sp = [(k, data[k]["median_speedup"]) for k in ks if data[k]["median_speedup"] is not None]
    right.plot([k for k, _ in sp], [v for _, v in sp], color=SERIES[0], linewidth=2, marker="o", markersize=6)
    right.axhline(1, color=INK_2, linewidth=1, linestyle=(0, (4, 3)))
    right.annotate("clang -O3", (ks[-1], 1), xytext=(0, 4), textcoords="offset points", ha="right",
                   fontsize=9, color=INK_2)
    right.set_xticks(ks)
    right.set_xlabel("rounds allowed")
    right.set_ylabel("median best speedup (x)")
    right.set_title("Speedup of the correct ones", fontweight="normal")
    _save(fig, path)


def chart_checks(data: dict, path: Path) -> None:
    plt = _plt()
    n = data["tests_passed"]
    levels = _check_levels(data)[:2]  # nothing checks after SMT, so its row has no false-pass rate
    fig, ax = plt.subplots(figsize=(6.4, 2.4))
    names = [lv[0] for lv in levels][::-1]
    vals = [lv[3] or 0 for lv in levels][::-1]
    bars = ax.barh(names, vals, 0.55, color=SERIES[1])
    for b, v in zip(bars, vals):
        ax.annotate(f"{v:.1f}%", (v, b.get_y() + b.get_height() / 2), xytext=(4, 0), textcoords="offset points",
                    va="center", fontsize=9, color=INK_2)
    ax.set_xlim(0, max(vals + [10]) * 1.25)
    ax.set_xlabel(f"% of accepted outputs later shown wrong ({n} passed the fixed tests)")
    ax.grid(axis="y", visible=False)
    ax.set_title("3. Are tests enough?")
    _save(fig, path)


def _check_levels(d: dict) -> list[tuple[str, int, int, float | None]]:
    """(level, accepted, of those known wrong, %)."""
    n, fz, sm = d["tests_passed"], d["caught_by_fuzz"], d["caught_by_smt"]
    rows = [("fixed tests only", n, fz + sm), ("tests + fuzzing", n - fz, sm)]
    return [(name, acc, wrong, 100 * wrong / acc if acc else None) for name, acc, wrong in rows]


def chart_categories(data: dict, path: Path) -> None:
    plt = _plt()
    cats = [c for c in data if sum(data[c].values())]
    keys = [("win", "faster than -O3"), ("tie", "tie (within 2%)"), ("loss", "slower"), ("none", "no correct version")]
    fig, ax = plt.subplots(figsize=(7, 3.4))
    left = [0] * len(cats)
    for i, (key, label) in enumerate(keys):
        vals = [data[c][key] for c in cats]
        ax.barh(cats, vals, 0.6, left=left, color=SERIES[i], label=label, edgecolor=SURFACE, linewidth=2)
        for j, v in enumerate(vals):
            if v:
                ax.annotate(str(v), (left[j] + v / 2, j), ha="center", va="center", fontsize=9, color=SURFACE)
        left = [a + b for a, b in zip(left, vals)]
    ax.invert_yaxis()
    from matplotlib.ticker import MaxNLocator

    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("functions")
    ax.grid(axis="y", visible=False)
    ax.set_title("4. Where does the agent win?")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=4, fontsize=9)
    _save(fig, path)


def chart_models(data: dict, path: Path) -> None:
    plt = _plt()
    arms = list(data)
    fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.4))
    bars = left.bar(arms, [data[a]["median_speedup"] or 0 for a in arms], 0.55, color=SERIES[0])
    _bar_labels(left, bars, "{:.2f}x")
    left.axhline(1, color=INK_2, linewidth=1, linestyle=(0, (4, 3)))
    left.set_ylabel("median speedup, verified (x)")
    left.set_title("5. Which model, at what cost?")
    bars = right.bar(arms, [(data[a]["tokens_per_verified"] or 0) / 1000 for a in arms], 0.55, color=SERIES[0])
    _bar_labels(right, bars, "{:.0f}k")
    right.set_ylabel("tokens per verified function (k)")
    right.set_title("Tokens spent", fontweight="normal")
    for ax in (left, right):
        ax.grid(axis="x", visible=False)
        ax.tick_params(axis="x", labelsize=9)
        ax.set_ylim(0, max(ax.get_ylim()[1], 1.2) * 1.15)  # room for the value labels
        for i, a in enumerate(arms):
            if not data[a]["verified"]:
                ax.annotate("none verified", (i, 0), xytext=(0, 4), textcoords="offset points", ha="center",
                            fontsize=9, color=INK_2)
    _save(fig, path)


def _save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    import matplotlib.pyplot as plt

    plt.close(fig)


# ----------------------------------------------------------------------------- markdown

def _pct(v: float | None) -> str:
    return "–" if v is None else f"{v:.0f}%"


def _table(header: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
    return "\n".join(out)


def headline(fb: dict, ck: dict) -> str | None:
    if "loop" not in fb or "single_shot" not in fb:
        return None
    x, y = fb["loop"]["faster"], fb["single_shot"]["faster"]
    if x is None or y is None:
        return None
    levels = _check_levels(ck)
    z = levels[0][3]
    s = (f"With feedback, the agent produced correct, faster code for {x:.0f}% of functions vs "
         f"{y:.0f}% single-shot ({_n(fb['loop']['runs'], 'function')})")
    if z is not None:
        s += f", and stronger verification caught {z:.0f}% of outputs that passed tests but were wrong"
    return s + "."


def write_examples(examples: list[Run], out: Path) -> list[Path]:
    from armtune.build import BASELINE_DIR

    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.md"):
        old.unlink()
    paths = []
    for i, r in enumerate(examples, 1):
        c_src = (BENCH_DIR / "functions" / f"{r.function}.c")
        o3 = BASELINE_DIR / f"{r.function}.O3.s"
        a = _best_attempt(r) or {}
        verdict = "proved equal by Z3" if _proved(r) else "passed tests and fuzzing (not proved)"
        ns = f" ({a['candidate_ns']:.2f} vs {a['baseline_ns']:.2f} ns/call)" if a.get("candidate_ns") else ""
        text = [f"# {r.function}: {r.best_speedup:.2f}x faster than clang -O3", "",
                f"Model `{r.model}`, run {r.id}, round {r.best_round}{ns}. Verification: {verdict}.", "",
                "## C source", "", "```c", c_src.read_text().strip() if c_src.exists() else "(missing)", "```", "",
                "## Side by side", "", "| clang -O3 | agent |", "|---|---|"]
        left = _asm_lines(o3.read_text() if o3.exists() else "")
        right = _asm_lines(r.best_asm or "")
        for k in range(max(len(left), len(right))):
            text.append(f"| `{left[k] if k < len(left) else ''}` | `{right[k] if k < len(right) else ''}` |")
        p = out / f"{i}_{r.function}.md"
        p.write_text("\n".join(text) + "\n")
        paths.append(p)
    return paths


def _asm_lines(asm: str) -> list[str]:
    """Instructions and labels only; directives and comments dropped, for a readable side-by-side."""
    out = []
    for line in asm.splitlines():
        code = line.split(";")[0].split("//")[0].rstrip()
        if not code.strip() or code.strip().startswith("."):
            continue
        out.append(" ".join(code.split()).replace("|", "\\|"))
    return out


def make_report(db: Path, out_dir: Path = REPORT_DIR, examples_dir: Path = EXAMPLES_DIR) -> Path:
    runs = load_runs(db)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.png"):
        old.unlink()
    fb, rd, ck, cat, md = feedback(runs), rounds(runs), checks(runs), categories(runs), models(runs)
    lines = ["# ArmTune results", "", f"Generated from `{db.name}`: {len(runs)} completed run(s). "
             "Regenerate with `armtune report`.", ""]
    if h := headline(fb, ck):
        lines += [f"**{h}**", ""]

    lines += ["## 1. Does feedback help?", ""]
    if fb:
        chart_feedback(fb, out_dir / "1_feedback.png")
        lines += ["![feedback](1_feedback.png)", "",
                  _table(["arm", "runs", "correct", "correct and faster"],
                         [[a, d["runs"], _pct(d["correct"]), _pct(d["faster"])] for a, d in fb.items()]), ""]
        dropped = sorted({f for d in fb.values() for f in d["dropped"]})
        if dropped:
            lines += [f"Compared on the functions every arm finished; left out (some arm has no finished run): "
                      f"{', '.join(dropped)}.", ""]
    else:
        lines += ["No `feedback` runs yet: `python experiments/run_all.py --only feedback`.", ""]

    lines += ["## 2. How many rounds are worth it?", ""]
    if any(d["runs"] for d in rd.values()):
        chart_rounds(rd, out_dir / "2_rounds.png")
        lines += ["![rounds](2_rounds.png)", "",
                  _table(["rounds", "correct", "correct and faster", "median speedup"],
                         [[k, _pct(d["correct"]), _pct(d["faster"]),
                           "–" if d["median_speedup"] is None else f"{d['median_speedup']:.2f}x"]
                          for k, d in rd.items()]), ""]
    else:
        lines += ["No `rounds` runs yet: `python experiments/run_all.py --only rounds`.", ""]

    lines += ["## 3. Are tests enough?", ""]
    if ck["tests_passed"]:
        chart_checks(ck, out_dir / "3_checks.png")
        lines += ["![checks](3_checks.png)", "",
                  _table(["accepted by", "accepted", "known wrong", "false-pass rate"],
                         [[n, acc, w, _pct(p)] for n, acc, w, p in _check_levels(ck)]
                         + [["tests + fuzzing + SMT", ck["tests_passed"] - ck["caught_by_fuzz"] - ck["caught_by_smt"],
                             "not measurable (nothing checks after it)", "–"]]), "",
                  f"Of the {ck['tests_passed']} outputs that passed the fixed tests: {ck['caught_by_fuzz']} failed "
                  f"fuzzing, {ck['caught_by_smt']} passed fuzzing but failed the Z3 proof, {ck['proved']} were "
                  f"proved equal and {ck['tested_only']} are tested only (no proof either way).", ""]
    else:
        lines += ["No attempt has passed the fixed tests yet.", ""]

    lines += ["## 4. Where does the agent win?", ""]
    if any(sum(v.values()) for v in cat.values()):
        chart_categories(cat, out_dir / "4_categories.png")
        lines += ["![categories](4_categories.png)", "",
                  _table(["category", "faster", "tie", "slower", "no correct version"],
                         [[c, v["win"], v["tie"], v["loss"], v["none"]] for c, v in cat.items() if sum(v.values())]),
                  ""]
    else:
        lines += ["No runs yet.", ""]

    lines += ["## 5. Which model, at what cost?", ""]
    if md:
        chart_models(md, out_dir / "5_models.png")
        lines += ["![models](5_models.png)", "",
                  _table(["model", "runs", "verified", "faster", "median speedup", "tokens / verified",
                          "cost / verified"],
                         [[a, d["runs"], d["verified"], d["faster"],
                           "–" if d["median_speedup"] is None else f"{d['median_speedup']:.2f}x",
                           "–" if d["tokens_per_verified"] is None else f"{d['tokens_per_verified']:,.0f}",
                           "–" if d["cost_per_verified"] is None else f"${d['cost_per_verified']:.3f}"]
                          for a, d in md.items()]), ""]
    else:
        lines += ["No `models` runs yet: `python experiments/run_all.py --only models`.", ""]

    examples = write_examples(best_examples(runs), examples_dir)
    lines += ["## Best wins over clang -O3", ""]
    if examples:
        rel = Path("..") / examples_dir.name
        lines += [f"- [{p.stem.split('_', 1)[1]}]({rel / p.name})" for p in examples] + [""]
    else:
        lines += ["None yet.", ""]
    report = out_dir / "report.md"
    report.write_text("\n".join(lines))
    return report
