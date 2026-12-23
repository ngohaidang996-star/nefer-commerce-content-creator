"""Model & AI role routing adapter over Antigravity Hub Bridge."""

from __future__ import annotations

from typing import Any

from integrations.ai_collaboration_hub.client import HubBridgeClient

TASK_TO_HUB_AGENT_ROLE: dict[str, dict[str, str]] = {
    "Research": {"agent_id": "agent-02-researcher", "name": "RESEARCHER", "preferred_provider": "gemini"},
    "Copywriting": {"agent_id": "agent-07-creative", "name": "CREATIVE DESIGNER", "preferred_provider": "anthropic"},
    "Reasoning": {"agent_id": "agent-03-strategist", "name": "STRATEGIST", "preferred_provider": "openai"},
    "Creative": {"agent_id": "agent-07-creative", "name": "CREATIVE DESIGNER", "preferred_provider": "anthropic"},
    "Data Analysis": {"agent_id": "agent-05-data-analyst", "name": "DATA ANALYST", "preferred_provider": "gemini"},
    "Verification": {"agent_id": "agent-09-qc", "name": "QUALITY CONTROLLER", "preferred_provider": "deepseek"},
    "Critique": {"agent_id": "agent-08-critic", "name": "CRITIC", "preferred_provider": "xai"},
}


def build_routing_plan(needs_visual: bool, needs_video: bool, needs_research: bool) -> dict[str, Any]:
    client = HubBridgeClient()
    providers_res = client.list_providers()
    providers = providers_res.get("providers", [])
    live_map = {p.get("id"): bool(p.get("liveReady")) for p in providers if isinstance(p, dict)}

    roles_needed = ["Data Analysis", "Copywriting", "Critique", "Verification"]
    if needs_research:
        roles_needed.insert(0, "Research")
    if needs_visual or needs_video:
        roles_needed.append("Creative")

    assignments: list[dict[str, Any]] = []
    for task_kind in roles_needed:
        spec = TASK_TO_HUB_AGENT_ROLE[task_kind]
        pref = spec["preferred_provider"]
        is_live = live_map.get(pref, False)
        assignments.append({
            "task_kind": task_kind,
            "hub_agent": spec["name"],
            "agent_id": spec["agent_id"],
            "preferred_provider": pref,
            "provider_live_ready": is_live,
            "execution_mode": "live" if is_live else "deterministic_local_plus_hub_demo",
        })

    return {
        "hub_offline": bool(providers_res.get("offline")),
        "live_providers_count": int(providers_res.get("liveProvidersCount", 0) or 0),
        "assignments": assignments,
    }
