"""Versioned SQLite persistence layer for NEFER AI CONTENT STUDIO."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "nefer_studio.db"
SCHEMA_VERSION = 1

_INIT_LOCK = threading.Lock()
_INITIALIZED_PATHS: set[str] = set()


def get_db_path() -> Path:
    custom = os.environ.get("NEFER_DB_PATH")
    if custom:
        return Path(custom)
    return DEFAULT_DB_PATH


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    try:
        init_schema(conn, str(db_path))
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_schema(conn: sqlite3.Connection, db_key: str = "") -> None:
    with _INIT_LOCK:
        if db_key and db_key in _INITIALIZED_PATHS:
            return
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS knowledge_items (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                source_url TEXT,
                published_at TEXT,
                collected_at TEXT NOT NULL,
                source_type TEXT NOT NULL,
                reliability_score INTEGER NOT NULL DEFAULT 70,
                relevance_score INTEGER NOT NULL DEFAULT 70,
                target_agents_json TEXT NOT NULL DEFAULT '[]',
                action_proposal TEXT NOT NULL DEFAULT '',
                verification_status TEXT NOT NULL DEFAULT 'new',
                content_hash TEXT NOT NULL UNIQUE,
                version INTEGER NOT NULL DEFAULT 1,
                conflict_note TEXT DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS knowledge_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id TEXT NOT NULL,
                version INTEGER NOT NULL,
                snapshot_json TEXT NOT NULL,
                changed_by TEXT NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS recommendations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                current_problem TEXT NOT NULL,
                proposed_solution TEXT NOT NULL,
                reference_source TEXT NOT NULL,
                expected_benefit TEXT NOT NULL,
                estimated_cost TEXT NOT NULL,
                risks TEXT NOT NULL,
                priority TEXT NOT NULL,
                impact_tier TEXT NOT NULL,
                test_plan TEXT NOT NULL,
                experiment_result TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                reviewed_by TEXT DEFAULT '',
                review_note TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS execution_traces (
                task_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                status TEXT NOT NULL,
                product_title TEXT DEFAULT '',
                brand_id TEXT DEFAULT '',
                agents_called_json TEXT NOT NULL,
                model_used TEXT NOT NULL,
                skills_retrieved_json TEXT NOT NULL,
                tools_used_json TEXT NOT NULL,
                knowledge_used_json TEXT NOT NULL DEFAULT '[]',
                latency_ms REAL NOT NULL DEFAULT 0,
                token_usage INTEGER NOT NULL DEFAULT 0,
                cost_usd REAL NOT NULL DEFAULT 0,
                step_results_json TEXT NOT NULL,
                errors_json TEXT NOT NULL DEFAULT '[]',
                blocked_count INTEGER NOT NULL DEFAULT 0,
                quality_score REAL,
                success INTEGER NOT NULL DEFAULT 1,
                human_feedback_rating INTEGER,
                human_feedback_note TEXT DEFAULT '',
                result_json TEXT NOT NULL,
                baseline_json TEXT DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS research_runs (
                run_id TEXT PRIMARY KEY,
                trigger_type TEXT NOT NULL,
                status TEXT NOT NULL,
                pipeline_stage TEXT NOT NULL,
                discoveries_count INTEGER NOT NULL DEFAULT 0,
                verified_count INTEGER NOT NULL DEFAULT 0,
                duplicates_skipped INTEGER NOT NULL DEFAULT 0,
                conflicts_detected INTEGER NOT NULL DEFAULT 0,
                errors_json TEXT NOT NULL DEFAULT '[]',
                summary TEXT NOT NULL,
                started_at TEXT NOT NULL,
                finished_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS scheduler_config (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                enabled INTEGER NOT NULL DEFAULT 0,
                cadence TEXT NOT NULL DEFAULT 'daily',
                interval_seconds INTEGER NOT NULL DEFAULT 86400,
                sources_json TEXT NOT NULL DEFAULT '[]',
                last_run_at TEXT,
                next_run_at TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS custom_brands (
                brand_id TEXT PRIMARY KEY,
                profile_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS skill_proposals (
                slug TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                repo_url TEXT NOT NULL,
                version TEXT NOT NULL,
                security_risk_score INTEGER NOT NULL,
                utility_score INTEGER NOT NULL,
                target_agents_json TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'proposed',
                previous_state_json TEXT DEFAULT '{}',
                updated_at TEXT NOT NULL
            );
            """
        )
        row = conn.execute("SELECT version FROM schema_migrations WHERE version = ?", (SCHEMA_VERSION,)).fetchone()
        if not row:
            from shared.schemas.contracts import utc_now_iso

            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (SCHEMA_VERSION, utc_now_iso()),
            )
        if db_key:
            _INITIALIZED_PATHS.add(db_key)


def json_loads_safe(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default
