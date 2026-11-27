"""ArmTune on real code: `armtune scan` and `armtune optimize` for a C project.

1. Scan: clang's JSON AST of each .c file lists its functions; a function qualifies if
   it takes and returns 32/64-bit integers (or read-only int32 arrays with a length),
   calls nothing, uses no globals, static state, floating point or inline assembly.
   Every other function is listed with the reason it was skipped.
2. Spec: the function is copied into a file of its own (with its file's #include and
   #define lines), argument types come from the code, input ranges default to the full
   type, and the test cases are the original's own results on edge inputs.
3. Undefined behaviour: the original is built with -fsanitize=undefined set to trap and
   run on every input fuzzing will use. If one traps (signed overflow, a bad shift,
   division by zero) the spec needs narrower ranges: ArmTune says which input, and the
   person edits specs/<name>.yaml. A function with UB in range is never optimised,
   because the original would not be a valid reference.
4. Optimise: the usual agent loop (tests, fuzzing, Z3, timing). Only results that are
   proved equal by Z3 and faster than clang -O3 are proposed: a .s file and a patch
   that compiles the C out when ARMTUNE_ASM is defined. Nothing in the project is
   changed by ArmTune itself.

Everything ArmTune writes goes to <project>/.armtune/.
"""

from __future__ import annotations

import difflib
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import yaml

from armtune.build import ARCH_FLAGS, BuildError, build_dylib, compile_to_asm
from armtune.runner import run_isolated
from armtune.spec import INT_BOUNDS, Arg, Config, FunctionSpec, SpecTest

WORKSPACE = ".armtune"
INT_TYPES = {  # canonical C types on arm64 macOS -> spec types
    "int": "int32", "signed int": "int32", "unsigned int": "uint32",
    "long": "int64", "long int": "int64", "signed long": "int64", "long long": "int64",
    "long long int": "int64", "unsigned long": "uint64", "unsigned long int": "uint64",
    "unsigned long long": "uint64", "unsigned long long int": "uint64",
}
LENGTH_NAMES = {"n", "len", "length", "count", "size", "num", "nelem", "nitems"}
ARRAY_LEN_RANGE = (0, 64)
SKIP_DIRS = {WORKSPACE, ".git", "build", "node_modules", ".venv", "venv"}


@dataclass
class Found:
    name: str
    file: Path
    line: int
    signature: str
    reason: str | None = None  # why it was skipped; None means it qualifies
    has_loop: bool = False
    spec: FunctionSpec | None = None
    ub: str | None = None  # an input with undefined behaviour: the ranges need narrowing
    text: str = ""  # the function's source, exactly as written in `file`

    @property
    def ready(self) -> bool:
        return self.reason is None and self.spec is not None and self.ub is None


# ----------------------------------------------------------------------------- scanning

def c_files(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    return sorted(p for p in path.rglob("*.c") if not (set(p.relative_to(path).parts[:-1]) & SKIP_DIRS))


def ast_functions(file: Path, clang: str = "clang") -> tuple[list[dict], dict[str, str]]:
    """Function definitions written in `file` itself (not in headers), from clang's JSON AST,
    and every typedef visible in it (name -> the type it names)."""
    proc = subprocess.run([clang, "-Xclang", "-ast-dump=json", "-fsyntax-only", *ARCH_FLAGS,
                           f"-I{file.parent}", str(file)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise BuildError(["clang", "-ast-dump", str(file)], proc.stderr)
    out, current, typedefs = [], None, {}
    for d in json.loads(proc.stdout).get("inner", []):
        if d.get("kind") == "TypedefDecl" and "name" in d:
            typedefs[d["name"]] = _canon(d["type"])
        loc = d.get("loc", {})
        loc = loc.get("expansionLoc", loc)
        if "file" in loc:
            current = loc["file"]
        in_main = current is not None and Path(current).resolve() == file.resolve() and "includedFrom" not in loc
        if d.get("kind") == "FunctionDecl" and in_main and not d.get("isImplicit") and \
                any(c.get("kind") == "CompoundStmt" for c in d.get("inner", [])):
            out.append(d)
    return out, typedefs


def _walk(node: dict):
    yield node
    for c in node.get("inner", []):
        yield from _walk(c)


def _canon(t: dict) -> str:
    return (t.get("desugaredQualType") or t["qualType"]).strip()


def resolve(t: str, typedefs: dict[str, str]) -> str:
    """A type spelled with typedefs (`const u32 *`) as its canonical C type (`const unsigned int *`)."""
    t = t.strip()
    pointer = t.endswith("*")
    base = t[:-1].strip() if pointer else t
    const = bool(re.search(r"\bconst\b", base))
    base = re.sub(r"\bconst\b", "", base).strip()
    for _ in range(20):
        if base not in typedefs:
            break
        nxt = typedefs[base]
        const = const or bool(re.search(r"\bconst\b", nxt))
        base = re.sub(r"\bconst\b", "", nxt).strip()
    out = f"const {base}" if const else base
    return f"{out} *" if pointer else out


def classify(d: dict, file: Path, typedefs: dict[str, str] | None = None) -> Found:
    """Whether ArmTune can work on this function, and its spec arguments if so."""
    name = d["name"]
    sig = d["type"]["qualType"]
    begin, end = _span(d)
    data = file.read_bytes()
    line = data[:begin].count(b"\n") + 1  # clang's JSON omits a line equal to the previous one
    found = Found(name, file, line, f"{sig.split('(')[0].strip()} {name}({sig.split('(', 1)[1]}",
                  text=data[begin:end].decode(errors="replace"))

    def skip(reason: str) -> Found:
        found.reason = reason
        return found

    if name == "main":
        return skip("main")
    if d.get("storageClass") == "static":
        return skip("static: no exported symbol to replace (make it non-static to try it)")
    if "expansionLoc" in d.get("range", {}).get("begin", {}):
        return skip("defined by a macro")
    typedefs = typedefs or {}
    canon = _canon(d["type"])
    if "..." in canon:
        return skip("variadic")
    ret = resolve(canon.split("(")[0], typedefs)
    if ret not in INT_TYPES:
        return skip(f"returns {ret}: only 32/64-bit integer results are supported")

    params = [c for c in d.get("inner", []) if c.get("kind") == "ParmVarDecl"]
    if len(params) > 8:
        return skip("more than 8 arguments")
    names = [p.get("name") or f"arg{i}" for i, p in enumerate(params)]
    types = [resolve(_canon(p["type"]), typedefs) for p in params]
    args: list[Arg] = []
    used_as_length: set[int] = set()
    for i, (n, t) in enumerate(zip(names, types)):
        if t in INT_TYPES:
            continue
        if t.endswith("*"):
            pointee = t[:-1].strip()
            if pointee != "const int":
                if pointee.replace("const", "").strip() == "int":
                    return skip(f"argument {n} is a pointer it may write through (make it const int *)")
                return skip(f"argument {n} is {t}: only read-only int32 arrays are supported")
            j = _length_param(i, names, types)
            if j is None:
                return skip(f"array {n} has no integer length argument (next argument, or one named n/len/count)")
            used_as_length.add(j)
            continue
        return skip(f"argument {n} is {t}: only 32/64-bit integers and int32 arrays are supported")
    for i, (n, t) in enumerate(zip(names, types)):
        if t.endswith("*"):
            j = _length_param(i, names, types)
            args.append(Arg(name=n, type="int32_array", length_arg=names[j], elem_range=INT_BOUNDS["int32"],
                            len_range=ARRAY_LEN_RANGE))
        else:
            args.append(Arg(name=n, type=INT_TYPES[t], range=INT_BOUNDS[INT_TYPES[t]]))  # written out to be edited

    body = next(c for c in d["inner"] if c.get("kind") == "CompoundStmt")
    local = {p["id"] for p in params}
    nodes = list(_walk(body))
    for node in nodes:
        if node.get("kind") == "VarDecl":
            if node.get("storageClass") == "static":
                return skip("keeps static state between calls")
            local.add(node["id"])
    has_branch = False
    for node in nodes:
        kind = node.get("kind")
        if kind == "CallExpr":
            return skip("calls another function")
        if kind in ("GCCAsmStmt", "MSAsmStmt"):
            return skip("contains inline assembly")
        if kind == "DeclRefExpr":
            ref = node.get("referencedDecl", {})
            if ref.get("kind") == "VarDecl" and ref.get("id") not in local:
                return skip(f"uses the global variable {ref.get('name')}")
            if ref.get("kind") == "FunctionDecl":
                return skip("uses a function pointer")
        t = node.get("type", {})
        if t and re.search(r"\b(float|double)\b", resolve(_canon(t), typedefs)):
            return skip("uses floating point")
        if kind in ("ForStmt", "WhileStmt", "DoStmt"):
            found.has_loop = True
        if kind in ("IfStmt", "ConditionalOperator", "SwitchStmt"):
            has_branch = True
    found.spec = FunctionSpec(
        name=name, returns=INT_TYPES[ret], args=args, tests=[],
        category="arrays" if any(a.type == "int32_array" for a in args) else
        "loops" if found.has_loop else "branches" if has_branch else "arithmetic",
        description=f"{name} from {file.name}:{line}")
    return found


def _length_param(i: int, names: list[str], types: list[str]) -> int | None:
    if i + 1 < len(types) and types[i + 1] in INT_TYPES:
        return i + 1
    for j, (n, t) in enumerate(zip(names, types)):
        if t in INT_TYPES and n.lower() in LENGTH_NAMES:
            return j
    return None


def _span(d: dict) -> tuple[int, int]:
    """Byte offsets of a declaration's text in its file."""
    return d["range"]["begin"]["offset"], d["range"]["end"]["offset"] + d["range"]["end"].get("tokLen", 1)


def extract(found: Found) -> str:
    """The function on its own: its file's #include (made absolute), #define and one-line typedef
    lines, then its text."""
    file = found.file
    head, lines = [], file.read_text(errors="replace").splitlines()
    k = 0
    while k < len(lines):
        line = lines[k]
        s = line.strip()
        if s.startswith("#include"):
            m = re.match(r'#\s*include\s*"([^"]+)"', s)
            head.append(f'#include "{(file.parent / m.group(1)).resolve()}"' if m else s)
        elif s.startswith("#define"):
            block = [line]
            while block[-1].rstrip().endswith("\\") and k + 1 < len(lines):
                k += 1
                block.append(lines[k])
            head.append("\n".join(block))
        elif s.startswith("typedef") and s.endswith(";") and not line[0].isspace():
            head.append(s)
        k += 1
    return f"/* {found.name}, extracted by armtune from {file} */\n" + "\n".join(head) + "\n\n" + found.text + "\n"


# ----------------------------------------------------------------------------- specs

def workspace(project: Path) -> Path:
    return (project if project.is_dir() else project.parent) / WORKSPACE


def make_spec(found: Found, ws: Path, cfg: Config) -> None:
    """Write src/, specs/ and baselines/ for a qualifying function; fill in tests and the UB check.

    Ranges in an existing specs/<name>.yaml are kept (that is where a person narrows them).
    """
    from armtune.verify.fuzz import generate_inputs

    src = ws / "src" / f"{found.name}.c"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text(extract(found))
    spec = found.spec.model_copy(update={"source": str(src), "baseline_dir": str(ws / "baselines")})
    spec_file = ws / "specs" / f"{found.name}.yaml"
    if spec_file.exists():
        old = yaml.safe_load(spec_file.read_text()) or {}
        ranges = {a["name"]: a for a in old.get("args", [])}
        spec = spec.model_copy(update={"args": [_keep_ranges(a, ranges.get(a.name)) for a in spec.args]})
    try:
        compile_to_asm(src, "O0", spec.baseline_asm("O0"), cfg.clang)
    except BuildError as e:
        first = next((ln for ln in e.stderr.splitlines() if "error" in ln), e.stderr.strip()[:200])
        found.reason = f"does not compile on its own: {first.split('error:')[-1].strip()}"
        return

    # Undefined behaviour on any input fuzzing will use makes the original useless as a reference.
    trap = build_dylib(src, clang=cfg.clang, flags=("-fsanitize=undefined", "-fsanitize-trap=undefined"))
    probe = spec.model_copy(update={"tests": []})
    inputs = generate_inputs(probe, cfg.fuzz_count, cfg.fuzz_seed)
    run = run_isolated(trap, probe, inputs, max(cfg.timeout_seconds, 30))
    if not run.ok:
        bad = inputs[len(run.outputs)]
        found.ub = (f"{'undefined behaviour or a crash' if run.error == 'crash' else 'too slow'} "
                    f"on {_short(bad)}: narrow the input ranges in {spec_file}")
    else:
        # The first fuzz inputs are edge-value combinations: the original's results on 8 of them are the tests.
        spec = spec.model_copy(update={"tests": [SpecTest(args=a, expected=o)
                                                 for a, o in zip(inputs[:8], run.outputs[:8])]})
    spec_file.parent.mkdir(parents=True, exist_ok=True)
    spec_file.write_text(f"# Generated by `armtune scan` from {found.file}. Edit the ranges to narrow them;\n"
                         "# they are kept on the next scan. Tests are the original's own results.\n"
                         + yaml.safe_dump(spec.model_dump(mode="json", exclude_none=True), sort_keys=False))
    found.spec = spec


def _keep_ranges(new: Arg, old: dict | None) -> Arg:
    if not old:
        return new
    keep = {k: tuple(old[k]) for k in ("range", "elem_range", "len_range") if old.get(k)}
    return new.model_copy(update=keep) if keep else new


def _short(args: dict) -> str:
    return ", ".join(f"{k}={v if not isinstance(v, list) or len(v) < 9 else str(v[:8])[:-1] + ', ...]'}"
                     for k, v in args.items())


def scan(project: Path, cfg: Config, log: Callable[[str], None] = lambda s: None) -> list[Found]:
    ws = workspace(project)
    out = []
    for file in c_files(project):
        try:
            decls, typedefs = ast_functions(file, cfg.clang)
        except BuildError as e:
            out.append(Found("(file)", file, 0, "", reason=f"clang could not parse it: {e.stderr.strip()[:200]}"))
            continue
        for d in decls:
            f = classify(d, file, typedefs)
            if f.reason is None:
                log(f"  checking {f.name} ({file.name}:{f.line})")
                make_spec(f, ws, cfg)
            out.append(f)
    return out


# ----------------------------------------------------------------------------- optimising

@dataclass
class Proposal:
    found: Found
    run_id: int | None = None
    outcome: str = ""
    speedup: float | None = None
    verdict: str | None = None
    asm_path: Path | None = None
    patch_path: Path | None = None
    error: str | None = None
    notes: list[str] = field(default_factory=list)


def optimize(project: Path, cfg: Config, llm, store, functions: list[str] | None = None,
             rounds: int | None = None, log: Callable[[str], None] = print) -> tuple[list[Found], list[Proposal]]:
    from armtune.agent import run_agent

    ws = workspace(project)
    found = scan(project, cfg, log)
    picked = [f for f in found if f.ready and (not functions or f.name in functions)]
    proposals = []
    for f in picked:
        log(f"optimising {f.name} ({f.file.name}:{f.line})")
        p = Proposal(f)
        try:
            res = run_agent(f.spec, llm, cfg, store, rounds, experiment=f"optimize:{_project_name(project)}",
                            on_round=lambda r: log(f"  round {r.round}: {r.status}"
                                                   + (f", {r.speedup:.2f}x ({r.verdict})" if r.speedup else "")))
        except Exception as e:  # one function's failure (API, quota, the original crashing) is not the sweep's
            p.error = f"{type(e).__name__}: {str(e)[:300]}"
            proposals.append(p)
            continue
        p.run_id, p.outcome, p.speedup = res.run_id, res.outcome, res.best_speedup
        if res.best_round is not None:
            best = next(r for r in res.rounds if r.round == res.best_round)
            p.verdict = best.verdict
        if res.outcome == "faster" and p.verdict == "proved":
            p.asm_path, p.patch_path = write_proposal(f, res.best_path.read_text(), ws, res.best_speedup)
        elif res.outcome == "faster":
            p.notes.append("faster but not proved by Z3, so not proposed")
        proposals.append(p)
    write_report(project, found, proposals, ws)
    return found, proposals


def _project_name(project: Path) -> str:
    return (project if project.is_dir() else project.parent).resolve().name


GUARD = "!(defined(__APPLE__) && defined(__aarch64__) && defined(ARMTUNE_ASM))"


def write_proposal(f: Found, asm: str, ws: Path, speedup: float) -> tuple[Path, Path]:
    out = ws / "out"
    out.mkdir(parents=True, exist_ok=True)
    asm_path = out / f"{f.name}.s"
    asm_path.write_text(f"; {f.name}: proved equal to the C in {f.file.name} by armtune (Z3), "
                        f"{speedup:.2f}x faster than clang -O3 in isolation.\n; Apple arm64 only.\n" + asm)
    text = f.file.read_text()
    new = text.replace(f.text, f"#if {GUARD}  /* armtune: {f.name} is in {WORKSPACE}/out/{f.name}.s */\n"
                               f"{f.text}\n#endif", 1)
    rel = f.file.name
    patch = "".join(difflib.unified_diff(text.splitlines(True), new.splitlines(True), f"a/{rel}", f"b/{rel}"))
    patch_path = out / f"{f.name}.patch"
    patch_path.write_text(patch)
    return asm_path, patch_path


def write_report(project: Path, found: list[Found], proposals: list[Proposal], ws: Path) -> Path:
    ws.mkdir(parents=True, exist_ok=True)
    by_name = {p.found.name: p for p in proposals}
    rows = []
    for f in found:
        where = f"{f.file.name}:{f.line}" if f.line else f.file.name
        p = by_name.get(f.name)
        if f.reason:
            status = f"skipped: {f.reason}"
        elif f.ub:
            status = f"needs input ranges: {f.ub}"
        elif p is None:
            status = "ready (not optimised in this run)"
        elif p.error:
            status = f"error: {p.error}"
        elif p.asm_path:
            status = f"**proposed: {p.speedup:.2f}x, proved** ({WORKSPACE}/out/{f.name}.s)"
        else:
            sp = f", best {p.speedup:.2f}x ({p.verdict})" if p.speedup else ""
            status = f"no proposal: {p.outcome}{sp}" + (f"; {'; '.join(p.notes)}" if p.notes else "")
        rows.append(f"| `{f.name}` | {where} | {status} |")
    proposed = [p for p in proposals if p.asm_path]
    lines = [f"# ArmTune report: {_project_name(project)}", "",
             f"{len(found)} function(s) found, {sum(f.ready for f in found)} ready, "
             f"{len(proposed)} proposed (proved equal by Z3 and faster than clang -O3).", "",
             "| Function | Where | Result |", "|---|---|---|", *rows, ""]
    if proposed:
        lines += ["## Using a proposal", "",
                  f"1. Add `{WORKSPACE}/out/<name>.s` to the build for Apple arm64.",
                  f"2. Apply `{WORKSPACE}/out/<name>.patch`, which compiles the C version out when "
                  "`ARMTUNE_ASM` is defined, and add `-DARMTUNE_ASM` for that build.",
                  "3. Time it in your program, not only here. The speedup was measured on calls "
                  "through a function pointer; if the compiler inlines the C into its callers, "
                  "the inlined C can be faster than a call to the assembly.", ""]
    report = ws / "report.md"
    report.write_text("\n".join(lines))
    return report
