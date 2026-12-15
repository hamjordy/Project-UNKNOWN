import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .config import settings


def _connect():
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def initialize():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS evolution_proposals (
                proposal_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                rationale TEXT NOT NULL,
                expected_benefit TEXT NOT NULL,
                risk_level TEXT NOT NULL,
                status TEXT NOT NULL,
                test_passed INTEGER,
                evaluation_score INTEGER,
                test_summary TEXT,
                created_at TEXT NOT NULL,
                reviewed_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS evolution_audit (
                audit_id TEXT PRIMARY KEY,
                proposal_id TEXT NOT NULL,
                event TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def _proposal(row):
    if row is None:
        return None
    item = dict(row)
    item["test_passed"] = None if item["test_passed"] is None else bool(item["test_passed"])
    return item


def _audit(conn, proposal_id, event, details):
    conn.execute(
        "INSERT INTO evolution_audit VALUES (?, ?, ?, ?, ?)",
        (str(uuid4()), proposal_id, event, details, datetime.now(timezone.utc).isoformat()),
    )


def create_proposal(data):
    now = datetime.now(timezone.utc).isoformat()
    proposal_id = str(uuid4())
    with _connect() as conn:
        conn.execute(
            """INSERT INTO evolution_proposals
            (proposal_id,title,description,rationale,expected_benefit,risk_level,status,created_at)
            VALUES (?,?,?,?,?,?,'pending_review',?)""",
            (proposal_id, data.title, data.description, data.rationale, data.expected_benefit, data.risk_level, now),
        )
        _audit(conn, proposal_id, "created", "Proposal submitted for human review")
        return _proposal(conn.execute("SELECT * FROM evolution_proposals WHERE proposal_id=?", (proposal_id,)).fetchone())


def get_proposal(proposal_id):
    with _connect() as conn:
        return _proposal(conn.execute("SELECT * FROM evolution_proposals WHERE proposal_id=?", (proposal_id,)).fetchone())


def list_proposals(limit=50):
    with _connect() as conn:
        return [_proposal(row) for row in conn.execute(
            "SELECT * FROM evolution_proposals ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()]


def evaluate_proposal(proposal_id, test_passed, score, summary):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM evolution_proposals WHERE proposal_id=?", (proposal_id,)).fetchone()
        if row is None:
            return None
        if row["status"] != "pending_review":
            raise ValueError("Only proposals awaiting review can be evaluated")
        status = "ready_for_approval" if test_passed and score >= 80 else "rejected_by_evaluation"
        conn.execute(
            """UPDATE evolution_proposals SET test_passed=?, evaluation_score=?, test_summary=?, status=?
            WHERE proposal_id=?""",
            (int(test_passed), score, summary, status, proposal_id),
        )
        _audit(conn, proposal_id, "evaluated", f"tests_passed={test_passed}; score={score}; status={status}")
        return _proposal(conn.execute("SELECT * FROM evolution_proposals WHERE proposal_id=?", (proposal_id,)).fetchone())


def review_proposal(proposal_id, approve):
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM evolution_proposals WHERE proposal_id=?", (proposal_id,)).fetchone()
        if row is None:
            return None
        if row["status"] != "ready_for_approval" and approve:
            raise ValueError("Approval requires a passing evaluation and score of at least 80")
        if row["status"] not in ("ready_for_approval", "rejected_by_evaluation", "pending_review"):
            raise ValueError("Proposal has already been reviewed")
        status = "approved" if approve else "rejected"
        conn.execute("UPDATE evolution_proposals SET status=?, reviewed_at=? WHERE proposal_id=?", (status, now, proposal_id))
        _audit(conn, proposal_id, status, "Explicit human review decision; no code was applied")
        return _proposal(conn.execute("SELECT * FROM evolution_proposals WHERE proposal_id=?", (proposal_id,)).fetchone())


def proposal_audit(proposal_id):
    with _connect() as conn:
        return [dict(row) for row in conn.execute(
            "SELECT * FROM evolution_audit WHERE proposal_id=? ORDER BY created_at", (proposal_id,)
        ).fetchall()]
