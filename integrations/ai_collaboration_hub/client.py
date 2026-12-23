"""Client adapter for the existing local AI Collaboration Hub Bridge (127.0.0.1:3456)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_HUB_URL = "http://127.0.0.1:3456"
DEFAULT_TOKEN_PATH = "~/.gemini/ai-collab-bridge.token"


class HubBridgeClient:
    def __init__(
        self,
        base_url: str | None = None,
        token_file: str | None = None,
        timeout_seconds: float = 4.0,
    ) -> None:
        raw_url = base_url or os.environ.get("HUB_BASE_URL", DEFAULT_HUB_URL)
        if not (raw_url.startswith("http://127.0.0.1") or raw_url.startswith("http://localhost")):
            raw_url = DEFAULT_HUB_URL
        self.base_url = raw_url.rstrip("/")
        self.token_file = Path(os.path.expanduser(token_file or os.environ.get("HUB_TOKEN_FILE", DEFAULT_TOKEN_PATH)))
        self.timeout_seconds = timeout_seconds

    def _read_token(self) -> str | None:
        try:
            if self.token_file.exists():
                tok = self.token_file.read_text(encoding="utf-8").strip()
                return tok or None
        except OSError:
            return None
        return None

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> tuple[bool, dict[str, Any]]:
        token = self._read_token()
        headers = {"Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        data_bytes = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        req = urllib.request.Request(
            f"{self.base_url}{path}",
            data=data_bytes,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                raw = resp.read().decode("utf-8")
                return True, json.loads(raw) if raw else {}
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            return False, {"error": "HUB_UNAVAILABLE", "detail": str(exc)}

    def health_check(self) -> dict[str, Any]:
        ok, data = self._request("GET", "/api/bridge/health")
        if not ok:
            return {
                "ok": False,
                "status": "offline",
                "liveProviders": 0,
                "demoReady": False,
                "error": data.get("detail", "Hub unreachable"),
            }
        return data

    def list_providers(self) -> dict[str, Any]:
        ok, data = self._request("GET", "/api/bridge/providers")
        if not ok:
            return {"liveProvidersCount": 0, "providers": [], "offline": True}
        return data

    def list_agents(self) -> dict[str, Any]:
        ok, data = self._request("GET", "/api/bridge/agents")
        if not ok:
            return {"agents": [], "offline": True}
        return data

    def submit_collaboration_task(
        self,
        *,
        session_id: str,
        user_request: str,
        project_context: str,
        required_skills: list[str],
        expected_output: str,
        constraints: str,
    ) -> dict[str, Any]:
        """Submit a scoped collaboration task to the existing Hub Bridge and preserve full trace."""
        health = self.health_check()
        if not health.get("ok"):
            return {
                "mode": "local_fallback",
                "hub_online": False,
                "live_providers": 0,
                "selected_agents": [],
                "detailed_findings": [],
                "executive_summary": None,
                "note": "Hub Bridge không phản hồi; Orchestrator chạy cục bộ hoàn chỉnh.",
            }

        live_providers = int(health.get("liveProviders", 0) or 0)
        payload = {
            "sessionId": session_id,
            "userRequest": user_request,
            "projectContext": project_context,
            "relevantFiles": [],
            "requiredSkills": required_skills,
            "expectedOutput": expected_output,
            "constraints": constraints,
            "complexity": "moderate",
            "taskType": "analysis",
            "executionMode": "auto",
            "waitForCompletion": True,
        }
        ok, res = self._request("POST", "/api/bridge/tasks", payload)
        if not ok:
            return {
                "mode": "local_fallback",
                "hub_online": True,
                "live_providers": live_providers,
                "selected_agents": [],
                "detailed_findings": [],
                "executive_summary": None,
                "note": f"Gửi task tới Hub Bridge không thành công ({res.get('detail')}); chạy cục bộ.",
            }

        task_id = res.get("taskId") or res.get("id")
        result_data: dict[str, Any] = res
        if task_id:
            ok_r, fetched = self._request("GET", f"/api/bridge/tasks/{task_id}/result")
            if ok_r:
                result_data = fetched

        return {
            "mode": "live" if live_providers > 0 else "demo_sandbox",
            "hub_online": True,
            "live_providers": live_providers,
            "task_id": task_id,
            "run_id": result_data.get("runId") or res.get("runId"),
            "task_category": result_data.get("taskCategory") or res.get("taskCategory"),
            "latency_ms": result_data.get("latencyMs"),
            "team_rationale": res.get("teamRationale"),
            "selected_agents": res.get("selectedAgents", []),
            "execution_status": result_data.get("executionStatus", res.get("status", "completed")),
            "executive_summary": result_data.get("executiveSummary"),
            "detailed_findings": result_data.get("detailedFindings", []),
            "warnings": result_data.get("warnings", res.get("warnings", [])),
            "note": (
                "Hub chạy với Live Provider."
                if live_providers > 0
                else "Hub đang ở chế độ Demo Sandbox (liveProviders=0); kết quả nghiệp vụ được tạo và kiểm chứng bởi NEFER Core."
            ),
        }
