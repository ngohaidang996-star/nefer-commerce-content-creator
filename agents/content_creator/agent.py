"""Public entrypoint for NEFER CONTENT INTELLIGENCE (Content Creator Agent)."""

from __future__ import annotations

from typing import Any

from agents.content_creator.orchestrator import orchestrate_content_creator


class NeferContentCreatorAgent:
    """Standalone, session-independent Content Creator Agent ready for Nefer Director."""

    name = "NEFER CONTENT INTELLIGENCE"
    display_name = "NEFER AI CONTENT STUDIO"
    version = "1.0.0"

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        return orchestrate_content_creator(payload)


def run_content_creator(payload: dict[str, Any]) -> dict[str, Any]:
    return NeferContentCreatorAgent().run(payload)
