"""Public entrypoint for NEFER CONTENT INTELLIGENCE (Content Creator Agent)."""

from __future__ import annotations

from typing import Any

from agents.content_creator.orchestrator import orchestrate_content_creator
from services.llm.provider import ModelProvider


class NeferContentCreatorAgent:
    """Standalone, session-independent Content Creator Agent ready for Nefer Director."""

    name = "NEFER CONTENT INTELLIGENCE"
    display_name = "NEFER AI CONTENT STUDIO"
    version = "2.0.0"

    def run(
        self,
        payload: dict[str, Any],
        *,
        model_provider: ModelProvider | None = None,
    ) -> dict[str, Any]:
        return orchestrate_content_creator(payload, model_provider=model_provider)


def run_content_creator(
    payload: dict[str, Any],
    *,
    model_provider: ModelProvider | None = None,
) -> dict[str, Any]:
    return NeferContentCreatorAgent().run(payload, model_provider=model_provider)
