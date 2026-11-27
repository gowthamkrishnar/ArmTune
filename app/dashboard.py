"""The hosted ArmTune dashboard: results, assembly, proofs, and a live Z3 checker.

    make dashboard   (Docker, at http://localhost:8080)
    make deploy      (Fly.io)

A small FastAPI server and one hand-built page (app/static/). It runs in a Linux
container, so it only reads what the Mac produced (results/armtune.db, results/proofs.json)
and runs the one check that needs no Mac: the Z3 proof, which is pure Python. Assembling,
tests, fuzzing and timing stay on the Mac.

Everything but /healthz and the sign-in page needs the password in
ARMTUNE_DASHBOARD_PASSWORD. With no password set the dashboard stays locked, unless
ARMTUNE_DASHBOARD_OPEN=1 (for running it on your own machine). Signing in sets a cookie
signed with a key derived from the password, so changing the password signs everyone out.

The data helpers below the routes are plain functions the tests call directly.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import sqlite3
import threading
import time
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from armtune import BENCH_DIR, REPO_ROOT, RESULTS_DIR
from armtune.spec import FunctionSpec, load_all_specs

DB = RESULTS_DIR / "armtune.db"
PROOFS = RESULTS_DIR / "proofs.json"
STATIC = Path(__file__).parent / "static"
FIXTURES = REPO_ROOT / "tests" / "fixtures"
PROOF_SECONDS = 30
MAX_ASM_BYTES = 20_000
SESSION_HOURS = 12
COOKIE = "armtune_session"
C_TYPES = {"int32": "int32_t", "uint32": "uint32_t", "int64": "int64_t", "uint64": "uint64_t",
           "int32_array": "const int32_t *"}
EXAMPLES = {  # hand-written popcount candidates, to try the checker
    "correct": ("Correct NEON popcount", "popcount_correct.s"),
    "rare": ("Wrong for one input in 2^32", "popcount_rare_bug.s"),
    "abi": ("Reads undefined register bits", "popcount_abi_bug.s"),
    "x19": ("Clobbers callee-saved x19", "popcount_clobbers_x19.s"),
    "rept": ("Hides code with .rept 0", "popcount_rept_hidden.s"),
}


# ----------------------------------------------------------------------------- access

def password_state() -> str:
    """"open" (local use), "locked" (no password configured), or "password"."""
    if os.environ.get("ARMTUNE_DASHBOARD_OPEN") == "1":
        return "open"
    return "password" if os.environ.get("ARMTUNE_DASHBOARD_PASSWORD") else "locked"


def password_ok(given: str) -> bool:
    expected = os.environ.get("ARMTUNE_DASHBOARD_PASSWORD", "")
    return bool(expected) and hmac.compare_digest(given.encode(), expected.encode())


def _session_key() -> bytes:
    return hashlib.sha256(b"armtune-session:" + os.environ.get("ARMTUNE_DASHBOARD_PASSWORD", "").encode()).digest()


def make_session(now: float | None = None) -> str:
    expires = str(int((now or time.time()) + SESSION_HOURS * 3600))
    return f"{expires}.{hmac.new(_session_key(), expires.encode(), 'sha256').hexdigest()}"


def session_ok(value: str | None, now: float | None = None) -> bool:
    if password_state() == "open":
        return True
    if password_state() == "locked" or not value or "." not in value:
        return False
    expires, sig = value.split(".", 1)
    good = hmac.new(_session_key(), expires.encode(), "sha256").hexdigest()
    return expires.isdigit() and hmac.compare_digest(sig, good) and int(expires) > (now or time.time())


# ----------------------------------------------------------------------------- data

def _connect(db: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def runs(db: Path = DB) -> list[dict]:
    if not db.exists():
        return []
    con = _connect(db)
    rows = [dict(r) for r in con.execute(
        "SELECT id, function, category, model, experiment, outcome, best_speedup, best_round, rounds_used,"
        " input_tokens + output_tokens AS tokens, started_at FROM runs ORDER BY id DESC")]
    con.close()
    for r in rows:
        exp = r["experiment"] or ""
        r["source"] = "your project" if exp.startswith("optimize:") else "benchmark"
        r["started_at"] = (r["started_at"] or "")[:16].replace("T", " ")
    return rows


def attempts(run_id: int, db: Path = DB) -> list[dict]:
    if not db.exists():
        return []
    con = _connect(db)
    cols = {r["name"] for r in con.execute("PRAGMA table_info(attempts)")}
    want = [c for c in ("id", "round", "status", "verdict", "speedup", "candidate_ns", "baseline_ns", "message",
                        "feedback", "asm", "response_text", "served_model", "input_tokens", "output_tokens",
                        "llm_seconds") if c in cols]
    rows = [dict(r) for r in con.execute(f"SELECT {', '.join(want)} FROM attempts WHERE run_id = ? ORDER BY round",
                                         (run_id,))]
    con.close()
    return rows


def attempt_counts(db: Path = DB) -> dict[str, int]:
    """How many benchmark attempts passed the fixed tests, and how many of those were wrong."""
    if not db.exists():
        return {"tests_passed": 0, "wrong": 0}
    con = _connect(db)
    row = con.execute(
        "SELECT SUM(a.status IN ('passed', 'timing_failed', 'fuzz_failed', 'smt_failed')),"
        " SUM(a.status IN ('fuzz_failed', 'smt_failed')) FROM attempts a JOIN runs r ON r.id = a.run_id"
        " WHERE r.experiment IS NULL OR r.experiment NOT LIKE 'optimize:%'").fetchone()
    con.close()
    return {"tests_passed": row[0] or 0, "wrong": row[1] or 0}


def proofs(path: Path = PROOFS) -> list[dict]:
    return json.loads(path.read_text()) if path.exists() else []


def summary(run_rows: list[dict], proof_rows: list[dict]) -> dict:
    bench = [r for r in run_rows if r["source"] == "benchmark"]
    done = [r for r in bench if r["outcome"] and r["outcome"] != "error"]
    best = max((r for r in done if r["best_speedup"]), key=lambda r: r["best_speedup"], default=None)
    o3 = [p for p in proof_rows if p["opt"] == "O3"]
    return {"functions": len({p["function"] for p in proof_rows}),
            "proved_o3": sum(p["verdict"] == "proved" for p in o3),
            "runs": len(done), "best_speedup": best["best_speedup"] if best else None,
            "best_function": best["function"] if best else None, "best_run": best["id"] if best else None}


def proof_table(proof_rows: list[dict]) -> list[dict]:
    """One row per function: category, -O2 and -O3 verdicts, -O3 time, note."""
    by: dict[str, dict] = {}
    for p in proof_rows:
        row = by.setdefault(p["function"], {"function": p["function"], "category": p["category"],
                                            "O2": "", "O3": "", "O3 seconds": None, "why not proved": ""})
        row[p["opt"]] = p["verdict"]
        if p["opt"] == "O3":
            row["O3 seconds"] = p["seconds"]
        if p["note"] and not row["why not proved"]:
            row["why not proved"] = p["note"]
    return sorted(by.values(), key=lambda r: (r["category"], r["function"]))


def signature(spec: FunctionSpec) -> str:
    args = ", ".join(f"{C_TYPES[a.type]}{'' if a.type == 'int32_array' else ' '}{a.name}" for a in spec.args)
    return f"{C_TYPES[spec.returns]} {spec.name}({args})"


def functions(proof_rows: list[dict]) -> list[dict]:
    specs = {s.name: s for s in load_all_specs()}
    out = []
    for row in proof_table(proof_rows):
        s = specs.get(row["function"])
        out.append({**row, "description": s.description if s else "", "signature": signature(s) if s else "",
                    "provable": bool(s) and all(a.type != "int32_array" for a in s.args)})
    return out


def function_detail(name: str) -> dict | None:
    specs = {s.name: s for s in load_all_specs()}
    s = specs.get(name)
    if s is None:
        return None
    o3 = s.baseline_asm("O3")
    return {"name": s.name, "category": s.category, "description": s.description, "signature": signature(s),
            "c": s.c_source().read_text() if s.c_source().exists() else "",
            "clang_o3": o3.read_text() if o3.exists() else "",
            "ranges": [{"name": a.name, "type": a.type, "range": a.range or a.elem_range} for a in s.args]}


def provable_specs() -> dict[str, FunctionSpec]:
    """Benchmark functions the prover can take: integer arguments only."""
    return {s.name: s for s in load_all_specs() if all(a.type != "int32_array" for a in s.args)}


def check_proof(spec: FunctionSpec, asm: str, timeout: float = PROOF_SECONDS):
    """Z3 proof of pasted assembly against the original, in a child process with a time limit.

    The original is the committed clang -O0 baseline, so no compiler is needed here.
    """
    from armtune.verify.smt import SmtResult, smt_check

    if len(asm.encode()) > MAX_ASM_BYTES:
        return SmtResult("unknown", f"assembly over {MAX_ASM_BYTES // 1000} KB is not checked here")
    reference = BENCH_DIR / "baselines" / f"{spec.name}.O0.s"
    return smt_check(spec, asm, timeout, reference=reference)


def explain(result) -> str:
    if result.verdict == "proved":
        return ("Proved: equal to the original C for every input in the spec's ranges, sp and the "
                "callee-saved registers restored, and no reliance on undefined argument bits.")
    if result.verdict == "failed":
        return f"Not correct: {result.reason}"
    return f"No proof either way: {result.reason}"


# ----------------------------------------------------------------------------- the web app

_PROOF_LOCK = threading.Lock()  # one proof at a time for the whole server


class ProveRequest(BaseModel):
    function: str
    asm: str


def create_app() -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    def secure(request: Request) -> bool:
        return request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"

    def need_session(request: Request) -> None:
        if not session_ok(request.cookies.get(COOKIE)):
            raise HTTPException(401, "sign in first")

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    @app.get("/healthz")
    def healthz():
        return PlainTextResponse("ok")

    @app.get("/")
    def index(request: Request):
        if not session_ok(request.cookies.get(COOKIE)):
            return RedirectResponse("/login", 303)
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})

    @app.get("/login")
    def login_page():
        return FileResponse(STATIC / "login.html", headers={"Cache-Control": "no-store"})

    @app.get("/api/access")
    def access():
        return {"state": password_state()}

    @app.post("/login")
    async def login(request: Request, password: str = Form("")):
        if password_state() == "locked":
            return RedirectResponse("/login?locked=1", 303)
        if not password_ok(password):
            await asyncio.sleep(1)  # slows down guessing
            return RedirectResponse("/login?wrong=1", 303)
        response = RedirectResponse("/", 303)
        response.set_cookie(COOKIE, make_session(), max_age=SESSION_HOURS * 3600, httponly=True,
                            secure=secure(request), samesite="strict")
        return response

    @app.post("/logout")
    def logout():
        response = RedirectResponse("/login", 303)
        response.delete_cookie(COOKIE)
        return response

    @app.get("/api/overview")
    def overview(request: Request):
        need_session(request)
        run_rows, proof_rows = runs(), proofs()
        return {"summary": summary(run_rows, proof_rows), "attempts": attempt_counts(),
                "functions": functions(proof_rows),
                "runs": [r for r in run_rows if r["outcome"] != "error"],
                "updated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(DB.stat().st_mtime)) if DB.exists() else None}

    @app.get("/api/function/{name}")
    def function(request: Request, name: str):
        need_session(request)
        d = function_detail(name)
        if d is None:
            raise HTTPException(404, "no such function")
        return d

    @app.get("/api/run/{run_id}")
    def run(request: Request, run_id: int):
        need_session(request)
        row = next((r for r in runs() if r["id"] == run_id), None)
        if row is None:
            raise HTTPException(404, "no such run")
        detail = function_detail(row["function"]) if row["source"] == "benchmark" else None
        return {"run": row, "attempts": attempts(run_id), "clang_o3": detail["clang_o3"] if detail else ""}

    @app.get("/api/examples")
    def examples(request: Request):
        need_session(request)
        return [{"id": k, "label": label, "asm": (FIXTURES / f).read_text()} for k, (label, f) in EXAMPLES.items()]

    @app.post("/api/prove")
    async def prove(request: Request, body: ProveRequest):
        need_session(request)
        spec = provable_specs().get(body.function)
        if spec is None:
            raise HTTPException(400, "that function cannot be proved here (array arguments are not modelled)")
        if not _PROOF_LOCK.acquire(blocking=False):
            return JSONResponse({"busy": True}, status_code=429)
        try:
            r = await asyncio.to_thread(check_proof, spec, body.asm)
        finally:
            _PROOF_LOCK.release()
        return {"verdict": r.verdict, "kind": r.kind, "reason": r.reason, "explanation": explain(r),
                "args": r.args, "expected": r.expected, "got": r.got, "paths": r.paths, "seconds": r.seconds}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.dashboard:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
