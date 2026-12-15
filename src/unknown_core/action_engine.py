import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .config import settings

_NAME = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9 _-]{0,59}$")
_ALLOWED_ACTION = "create_workspace"


def _connect():
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def initialize():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS action_proposals (
                action_id TEXT PRIMARY KEY,
                action_type TEXT NOT NULL,
                workspace_name TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                result_json TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS action_audit (
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_id TEXT NOT NULL,
                event TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def _record(conn, action_id, event, details):
    conn.execute(
        "INSERT INTO action_audit (action_id, event, details, created_at) VALUES (?, ?, ?, ?)",
        (action_id, event, details, datetime.now(timezone.utc).isoformat()),
    )


def _item(row):
    if row is None:
        return None
    item = dict(row)
    item["result"] = json.loads(item.pop("result_json")) if item.get("result_json") else None
    return item


def create_proposal(action_id: str, action_type: str, workspace_name: str):
    if action_type != _ALLOWED_ACTION:
        raise ValueError("Action type is not allowlisted")
    if not _NAME.fullmatch(workspace_name) or workspace_name in {".", ".."}:
        raise ValueError("Workspace name must be a simple folder name")
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            "INSERT INTO action_proposals VALUES (?, ?, ?, 'pending_approval', ?, ?, NULL)",
            (action_id, action_type, workspace_name, now, now),
        )
        _record(conn, action_id, "proposed", "Allowlisted local workspace creation requested")
        return _item(conn.execute("SELECT * FROM action_proposals WHERE action_id=?", (action_id,)).fetchone())


def get_proposal(action_id: str):
    with _connect() as conn:
        return _item(conn.execute("SELECT * FROM action_proposals WHERE action_id=?", (action_id,)).fetchone())


def list_proposals(limit: int = 50):
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM action_proposals ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [_item(row) for row in rows]


def review_proposal(action_id: str, approve: bool):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM action_proposals WHERE action_id=?", (action_id,)).fetchone()
        if row is None:
            return None
        if row["status"] != "pending_approval":
            raise ValueError("Only pending actions can be reviewed")
        status = "approved" if approve else "rejected"
        now = datetime.now(timezone.utc).isoformat()
        conn.execute("UPDATE action_proposals SET status=?, updated_at=? WHERE action_id=?", (status, now, action_id))
        _record(conn, action_id, status, "Approval decision recorded; execution remains separately gated")
        return _item(conn.execute("SELECT * FROM action_proposals WHERE action_id=?", (action_id,)).fetchone())


def execute_proposal(action_id: str):
    if not settings.enable_local_actions:
        raise PermissionError("Local action execution is disabled by configuration")
    root = Path(settings.workspace_path).expanduser().resolve()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM action_proposals WHERE action_id=?", (action_id,)).fetchone()
        if row is None:
            return None
        if row["status"] != "approved":
            raise ValueError("Action must be approved before execution")
        if row["action_type"] != _ALLOWED_ACTION:
            raise ValueError("Action type is not allowlisted")
        root.mkdir(parents=True, exist_ok=True)
        target = (root / row["workspace_name"]).resolve()
        if target.parent != root:
            raise ValueError("Workspace path escapes the configured workspace root")
        target.mkdir(exist_ok=False)
        result = {"created": True, "workspace_path": str(target)}
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "UPDATE action_proposals SET status='executed', updated_at=?, result_json=? WHERE action_id=? AND status='approved'",
            (now, json.dumps(result), action_id),
        )
        _record(conn, action_id, "executed", "Created one empty directory inside the configured workspace root")
        return _item(conn.execute("SELECT * FROM action_proposals WHERE action_id=?", (action_id,)).fetchone())


def audit(action_id: str):
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM action_audit WHERE action_id=? ORDER BY audit_id", (action_id,)).fetchall()
        return [dict(row) for row in rows]
