"""Real background Research Scheduler backed by SQLite state & threading worker."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta, timezone
from typing import Any

from services.intelligence.learning_engine import run_learning_pipeline
from services.storage.nefer_db import get_conn, json_loads_safe
from shared.schemas.contracts import utc_now_iso

CADENCE_SECONDS = {
    "daily": 86400,
    "weekly": 604800,
    "monthly": 2592000,
}


class ResearchScheduler:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def _ensure_row(self) -> dict[str, Any]:
        now = utc_now_iso()
        with get_conn() as conn:
            row = conn.execute("SELECT * FROM scheduler_config WHERE id = 1").fetchone()
            if not row:
                conn.execute(
                    """
                    INSERT INTO scheduler_config (id, enabled, cadence, interval_seconds, sources_json, last_run_at, next_run_at, updated_at)
                    VALUES (1, 0, 'daily', 86400, '[]', NULL, NULL, ?)
                    """,
                    (now,),
                )
                row = conn.execute("SELECT * FROM scheduler_config WHERE id = 1").fetchone()
        return {
            "enabled": bool(row["enabled"]),
            "cadence": row["cadence"],
            "interval_seconds": int(row["interval_seconds"]),
            "sources": json_loads_safe(row["sources_json"], []),
            "last_run_at": row["last_run_at"],
            "next_run_at": row["next_run_at"],
            "updated_at": row["updated_at"],
            "worker_alive": bool(self._thread and self._thread.is_alive()),
        }

    def get_status(self) -> dict[str, Any]:
        return self._ensure_row()

    def configure(
        self,
        *,
        cadence: str | None = None,
        interval_seconds: int | None = None,
        sources: list[str] | None = None,
    ) -> dict[str, Any]:
        cur = self._ensure_row()
        new_cadence = cadence if cadence in CADENCE_SECONDS else cur["cadence"]
        new_interval = int(interval_seconds) if interval_seconds and interval_seconds >= 30 else CADENCE_SECONDS[new_cadence]
        new_sources = [s.strip() for s in sources if s.strip()] if sources is not None else cur["sources"]
        now = utc_now_iso()
        with get_conn() as conn:
            conn.execute(
                """
                UPDATE scheduler_config
                SET cadence = ?, interval_seconds = ?, sources_json = ?, updated_at = ?
                WHERE id = 1
                """,
                (new_cadence, new_interval, json.dumps(new_sources, ensure_ascii=False), now),
            )
        return self.get_status()

    def run_now(self, trigger_type: str | None = None) -> dict[str, Any]:
        cfg = self._ensure_row()
        trig = trigger_type or cfg["cadence"] or "manual"
        res = run_learning_pipeline(trigger_type=trig, extra_urls=cfg["sources"])
        now_dt = datetime.now(timezone.utc).replace(microsecond=0)
        next_dt = now_dt + timedelta(seconds=cfg["interval_seconds"])
        with get_conn() as conn:
            conn.execute(
                "UPDATE scheduler_config SET last_run_at = ?, next_run_at = ?, updated_at = ? WHERE id = 1",
                (now_dt.isoformat(), next_dt.isoformat(), now_dt.isoformat()),
            )
        return {"run": res, "scheduler": self.get_status()}

    def start(self) -> dict[str, Any]:
        with self._lock:
            cur = self._ensure_row()
            now_dt = datetime.now(timezone.utc).replace(microsecond=0)
            next_dt = now_dt + timedelta(seconds=cur["interval_seconds"])
            with get_conn() as conn:
                conn.execute(
                    "UPDATE scheduler_config SET enabled = 1, next_run_at = ?, updated_at = ? WHERE id = 1",
                    (next_dt.isoformat(), now_dt.isoformat()),
                )
            if not (self._thread and self._thread.is_alive()):
                self._stop_event.clear()
                self._thread = threading.Thread(target=self._loop, name="nefer-research-scheduler", daemon=True)
                self._thread.start()
        return self.get_status()

    def pause(self) -> dict[str, Any]:
        with self._lock:
            self._stop_event.set()
            now = utc_now_iso()
            with get_conn() as conn:
                conn.execute(
                    "UPDATE scheduler_config SET enabled = 0, next_run_at = NULL, updated_at = ? WHERE id = 1",
                    (now,),
                )
        return self.get_status()

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            cfg = self._ensure_row()
            if not cfg["enabled"]:
                break
            wait_sec = min(max(30, cfg["interval_seconds"]), 3600)
            if self._stop_event.wait(timeout=wait_sec):
                break
            cfg = self._ensure_row()
            if cfg["enabled"]:
                try:
                    self.run_now(trigger_type=cfg["cadence"])
                except Exception:
                    pass


RESEARCH_SCHEDULER = ResearchScheduler()
