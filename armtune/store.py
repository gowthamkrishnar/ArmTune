"""SQLite logging of every run and every attempt (results/armtune.db)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from armtune import RESULTS_DIR

DEFAULT_DB = RESULTS_DIR / "armtune.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id              INTEGER PRIMARY KEY,
    function        TEXT NOT NULL,
    category        TEXT NOT NULL,
    model           TEXT NOT NULL,
    max_rounds      INTEGER NOT NULL,
    experiment      TEXT,
    config          TEXT NOT NULL,       -- JSON
    started_at      TEXT NOT NULL,
    finished_at     TEXT,
    outcome         TEXT,                -- faster | verified_not_faster | no_verified | error
    best_round      INTEGER,
    best_speedup    REAL,
    best_asm        TEXT,
    rounds_used     INTEGER,
    input_tokens    INTEGER DEFAULT 0,
    output_tokens   INTEGER DEFAULT 0,
    cost_usd        REAL,
    error           TEXT
);
CREATE TABLE IF NOT EXISTS attempts (
    id              INTEGER PRIMARY KEY,
    run_id          INTEGER NOT NULL REFERENCES runs(id),
    round           INTEGER NOT NULL,
    status          TEXT NOT NULL,       -- passed | assemble_error | rejected | test_failed | fuzz_failed | smt_failed | no_assembly
    message         TEXT,                -- verifier message / counterexample
    feedback        TEXT,                -- what was sent back to the model
    speedup         REAL,                -- baseline_ns / candidate_ns, verified candidates only
    baseline_ns     REAL,
    candidate_ns    REAL,
    tests_checked   INTEGER,
    fuzz_checked    INTEGER,
    asm             TEXT,
    response_text   TEXT,
    served_model    TEXT,
    fallback_used   INTEGER DEFAULT 0,
    stop_reason     TEXT,
    input_tokens    INTEGER,
    output_tokens   INTEGER,
    cache_read_tokens  INTEGER,
    cache_write_tokens INTEGER,
    cost_usd        REAL,
    llm_seconds     REAL,
    created_at      TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS attempts_run ON attempts(run_id);
CREATE TABLE IF NOT EXISTS rechecks (      -- `armtune recheck`: every tests-passed attempt, checked again
    id              INTEGER PRIMARY KEY,
    attempt_id      INTEGER NOT NULL REFERENCES attempts(id),
    status          TEXT NOT NULL,       -- verify() status with fuzzing + SMT
    verdict         TEXT NOT NULL,       -- proved | tested-only | failed
    smt_verdict     TEXT,
    smt_detail      TEXT,
    message         TEXT,
    checked_at      TEXT NOT NULL
);
"""

# Columns added after the first schema; existing databases get them on open.
MIGRATIONS = {
    "attempts": [("verdict", "TEXT"), ("smt_verdict", "TEXT"), ("smt_detail", "TEXT")],
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path = DEFAULT_DB):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        for table, cols in MIGRATIONS.items():
            have = {r["name"] for r in self.db.execute(f"PRAGMA table_info({table})")}
            for name, type_ in cols:
                if name not in have:
                    self.db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {type_}")
        self.db.commit()

    def start_run(self, function: str, category: str, model: str, max_rounds: int, config: dict,
                  experiment: str | None = None) -> int:
        cur = self.db.execute(
            "INSERT INTO runs (function, category, model, max_rounds, experiment, config, started_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (function, category, model, max_rounds, experiment, json.dumps(config), _now()))
        self.db.commit()
        return cur.lastrowid

    def log_attempt(self, run_id: int, round: int, status: str, **fields) -> int:
        cols = ["run_id", "round", "status", "created_at", *fields]
        vals = [run_id, round, status, _now(), *fields.values()]
        cur = self.db.execute(
            f"INSERT INTO attempts ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})", vals)
        self.db.commit()
        return cur.lastrowid

    def finish_run(self, run_id: int, **fields) -> None:
        fields["finished_at"] = _now()
        sets = ", ".join(f"{k} = ?" for k in fields)
        self.db.execute(f"UPDATE runs SET {sets} WHERE id = ?", [*fields.values(), run_id])
        self.db.commit()

    def run(self, run_id: int) -> sqlite3.Row:
        return self.db.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()

    def attempts(self, run_id: int) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM attempts WHERE run_id = ? ORDER BY round", (run_id,)).fetchall()

    def tests_passed_attempts(self, run_id: int | None = None) -> list[sqlite3.Row]:
        """Attempts whose candidate passed the spec's fixed tests (whatever happened after)."""
        sql = ("SELECT a.*, r.function FROM attempts a JOIN runs r ON r.id = a.run_id"
               " WHERE a.status IN ('passed', 'timing_failed', 'fuzz_failed', 'smt_failed') AND a.asm IS NOT NULL"
               " AND (r.experiment IS NULL OR r.experiment NOT LIKE 'optimize:%')")  # benchmark runs only
        args: tuple = ()
        if run_id is not None:
            sql += " AND a.run_id = ?"
            args = (run_id,)
        return self.db.execute(sql + " ORDER BY a.id", args).fetchall()

    def log_recheck(self, attempt_id: int, status: str, verdict: str, smt_verdict: str | None,
                    smt_detail: str | None, message: str) -> None:
        self.db.execute("INSERT INTO rechecks (attempt_id, status, verdict, smt_verdict, smt_detail, message,"
                        " checked_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (attempt_id, status, verdict, smt_verdict, smt_detail, message, _now()))
        self.db.commit()

    def close(self) -> None:
        self.db.close()
