"""Execution state tracker for NEFER CONTENT INTELLIGENCE."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentExecutionState:
    case_id: str
    session_id: str
    started_at: float = field(default_factory=time.perf_counter)
    sub_agent_steps: list[dict[str, Any]] = field(default_factory=list)
    skills_used: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    hub_collaboration: dict[str, Any] = field(default_factory=dict)

    def record_step(
        self,
        *,
        name: str,
        status: str,
        summary: str,
        duration_ms: float,
        evidence: list[str] | None = None,
    ) -> None:
        self.sub_agent_steps.append({
            "sub_agent": name,
            "status": status,
            "summary": summary,
            "duration_ms": round(duration_ms, 2),
            "evidence": evidence or [],
        })

    def elapsed_ms(self) -> float:
        return round((time.perf_counter() - self.started_at) * 1000, 2)
