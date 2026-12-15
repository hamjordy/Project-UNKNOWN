import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .config import settings


def _connect() -> sqlite3.Connection:
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def initialize() -> None:
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS event_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                summary TEXT NOT NULL,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memory_entries (
                memory_id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL,
                trust_level TEXT NOT NULL,
                tags_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS creator_drafts (
                draft_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                purpose TEXT NOT NULL,
                files_json TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS lab_runs (
                run_id TEXT PRIMARY KEY,
                draft_id TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                objective TEXT NOT NULL,
                status TEXT NOT NULL,
                steps_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def add_event(event_type: str, summary: str, source: str) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        cursor = conn.execute(
            "INSERT INTO event_log (event_type, summary, source, created_at) VALUES (?, ?, ?, ?)",
            (event_type, summary, source, created_at),
        )
        row = conn.execute("SELECT * FROM event_log WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)


def recent_events(limit: int = 50) -> list[dict]:
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM event_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(row) for row in rows]


def _task_from_row(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    result["steps"] = json.loads(result.pop("steps_json"))
    return result


def create_task(task_id: str, objective: str, steps: list[dict]) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO tasks (task_id, objective, status, steps_json, created_at) VALUES (?, ?, ?, ?, ?)",
            (task_id, objective, "planned", json.dumps(steps), created_at),
        )
        return _task_from_row(conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone())


def get_task(task_id: str) -> dict | None:
    with _connect() as conn:
        return _task_from_row(conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone())


def update_task_step(task_id: str, step_id: str, new_step_status: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
        task = _task_from_row(row)
        if task is None:
            return None
        step = next((item for item in task["steps"] if item["step_id"] == step_id), None)
        if step is None:
            return None
        allowed = {
            "pending": {"in_progress", "blocked"},
            "in_progress": {"completed", "blocked"},
            "blocked": {"pending"},
            "completed": set(),
        }
        if new_step_status not in allowed[step["status"]]:
            raise ValueError(f"Invalid step transition: {step['status']} -> {new_step_status}")
        step["status"] = new_step_status
        statuses = [item["status"] for item in task["steps"]]
        if all(status == "completed" for status in statuses):
            task_status = "completed"
        elif any(status == "blocked" for status in statuses):
            task_status = "blocked"
        elif any(status == "in_progress" for status in statuses):
            task_status = "in_progress"
        else:
            task_status = "planned"
        conn.execute(
            "UPDATE tasks SET status = ?, steps_json = ? WHERE task_id = ?",
            (task_status, json.dumps(task["steps"]), task_id),
        )
        return _task_from_row(conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone())


def create_memory(memory_id: str, category: str, title: str, content: str, source: str, trust_level: str, tags: list[str]) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memory_entries (
                memory_id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL,
                trust_level TEXT NOT NULL,
                tags_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute(
            """INSERT INTO memory_entries
            (memory_id, category, title, content, source, trust_level, tags_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (memory_id, category, title, content, source, trust_level, json.dumps(tags), created_at),
        )
        return _memory_from_row(conn.execute(
            "SELECT * FROM memory_entries WHERE memory_id = ?", (memory_id,)
        ).fetchone())


def _memory_from_row(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    result["tags"] = json.loads(result.pop("tags_json"))
    return result


def get_memory(memory_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM memory_entries WHERE memory_id = ?", (memory_id,)
        ).fetchone()
        return _memory_from_row(row)


def search_memories(query: str = "", category: str = "", limit: int = 20) -> list[dict]:
    clauses = []
    values: list = []
    if query:
        pattern = f"%{query}%"
        clauses.append("(title LIKE ? OR content LIKE ? OR source LIKE ? OR tags_json LIKE ?)")
        values.extend([pattern, pattern, pattern, pattern])
    if category:
        clauses.append("category = ?")
        values.append(category)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    with _connect() as conn:
        # The table is created during app startup; this also supports direct module use.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS memory_entries (
                memory_id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL,
                trust_level TEXT NOT NULL,
                tags_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        rows = conn.execute(
            "SELECT * FROM memory_entries" + where + " ORDER BY created_at DESC LIMIT ?",
            (*values, limit),
        ).fetchall()
        return [_memory_from_row(row) for row in rows]


def create_creator_draft(draft_id: str, name: str, purpose: str, files: list[dict]) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS creator_drafts (
                draft_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                purpose TEXT NOT NULL,
                files_json TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute(
            """INSERT INTO creator_drafts
            (draft_id, name, purpose, files_json, status, created_at)
            VALUES (?, ?, ?, ?, 'draft', ?)""",
            (draft_id, name, purpose, json.dumps(files), created_at),
        )
        return _creator_from_row(conn.execute(
            "SELECT * FROM creator_drafts WHERE draft_id = ?", (draft_id,)
        ).fetchone())


def _creator_from_row(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    result["files"] = json.loads(result.pop("files_json"))
    return result


def get_creator_draft(draft_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM creator_drafts WHERE draft_id = ?", (draft_id,)
        ).fetchone()
        return _creator_from_row(row)


def create_lab_run(run_id: str, draft_id: str, result: dict) -> dict:
    created_at = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO lab_runs (run_id, draft_id, result_json, created_at) VALUES (?, ?, ?, ?)",
            (run_id, draft_id, json.dumps(result), created_at),
        )
        return _lab_from_row(conn.execute("SELECT * FROM lab_runs WHERE run_id = ?", (run_id,)).fetchone())


def _lab_from_row(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    result.update(json.loads(result.pop("result_json")))
    return result


def get_lab_run(run_id: str) -> dict | None:
    with _connect() as conn:
        return _lab_from_row(conn.execute("SELECT * FROM lab_runs WHERE run_id = ?", (run_id,)).fetchone())
