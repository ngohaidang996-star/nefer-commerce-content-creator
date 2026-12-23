"""Observability helper: local JSONL trace log + optional Langfuse integration."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from src.config import CONFIG


def log_graph_trace(event: dict[str, Any]) -> None:
    """Append structured turn trace to JSONL log and forward to Langfuse if configured."""
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **event,
    }
    try:
        CONFIG.log_jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        with CONFIG.log_jsonl_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
    except Exception:
        pass

    if CONFIG.has_langfuse():
        try:
            from langfuse import Langfuse

            lf = Langfuse(
                public_key=CONFIG.langfuse_public_key,
                secret_key=CONFIG.langfuse_secret_key,
                host=CONFIG.langfuse_host,
            )
            lf.trace(
                name="nefer_langgraph_turn",
                session_id=str(record.get("thread_id") or "default"),
                metadata={
                    "intent": record.get("intent"),
                    "nodes_executed": record.get("nodes_executed"),
                    "elapsed_ms": record.get("elapsed_ms"),
                    "total_tokens": record.get("total_tokens"),
                    "errors": record.get("errors"),
                },
            )
            lf.flush()
        except Exception:
            pass
