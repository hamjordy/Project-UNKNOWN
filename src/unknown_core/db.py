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
