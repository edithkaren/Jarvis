import json
import math
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from app.core.config import settings

_lock = threading.RLock()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _lock:
        conn = _get_conn()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    model_used TEXT,
                    agent_name TEXT,
                    metadata TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    tier TEXT NOT NULL,
                    content TEXT NOT NULL,
                    summary TEXT,
                    source_type TEXT NOT NULL DEFAULT 'verified',
                    metadata TEXT NOT NULL DEFAULT '{}',
                    embedding TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'pending',
                    priority TEXT NOT NULL DEFAULT 'medium',
                    assigned_agent TEXT DEFAULT 'personal_assistant',
                    due_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS agent_executions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    intent TEXT NOT NULL,
                    input_payload TEXT NOT NULL,
                    output_payload TEXT NOT NULL,
                    status TEXT NOT NULL,
                    requires_confirmation INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT,
                    duration_ms INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS integration_connections (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    status TEXT NOT NULL,
                    scopes TEXT NOT NULL DEFAULT '[]',
                    encrypted_access_token TEXT,
                    encrypted_refresh_token TEXT,
                    expires_at TEXT,
                    updated_at TEXT NOT NULL,
                    UNIQUE(user_id, provider)
                );
                CREATE TABLE IF NOT EXISTS automation_workflows (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    trigger_type TEXT NOT NULL,
                    cron_expr TEXT,
                    n8n_webhook_url TEXT,
                    config TEXT NOT NULL DEFAULT '{}',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    last_run_at TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    resource TEXT NOT NULL,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    details TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS system_state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            conn.execute(
                "INSERT OR IGNORE INTO system_state (key, value, updated_at) VALUES (?, ?, ?)",
                ("emergency_stop", "false", _utc_now()),
            )
            conn.commit()
        finally:
            conn.close()


def is_emergency_stopped() -> bool:
    with _lock:
        conn = _get_conn()
        try:
            row = conn.execute("SELECT value FROM system_state WHERE key = 'emergency_stop'").fetchone()
            return bool(row and row["value"] == "true")
        finally:
            conn.close()


def set_emergency_stop(stopped: bool, user_id: str) -> bool:
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                "INSERT OR REPLACE INTO system_state (key, value, updated_at) VALUES (?, ?, ?)",
                ("emergency_stop", "true" if stopped else "false", _utc_now()),
            )
            conn.commit()
        finally:
            conn.close()
    log_audit(
        user_id=user_id,
        event_type="security",
        actor=user_id,
        resource="system_state",
        action="emergency_stop_toggle",
        status="stopped" if stopped else "resumed",
        details={"emergency_stop": stopped},
    )
    return stopped


def log_audit(
    user_id: str,
    event_type: str,
    actor: str,
    resource: str,
    action: str,
    status: str,
    details: Optional[dict[str, Any]] = None,
) -> str:
    audit_id = str(uuid.uuid4())
    with _lock:
        conn = _get_conn()
        try:
            conn.execute(
                """
                INSERT INTO audit_logs (id, user_id, event_type, actor, resource, action, status, details, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (audit_id, user_id, event_type, actor, resource, action, status, json.dumps(details or {}), _utc_now()),
            )
            conn.commit()
        finally:
            conn.close()
    return audit_id


def simple_embedding(text: str, dims: int = 64) -> list[float]:
    vec = [0.0] * dims
    for token in text.lower().split():
        idx = hash(token) % dims
        vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))
