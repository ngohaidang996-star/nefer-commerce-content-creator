"""Pydantic output schemas for the 3-agent sequential CrewAI node."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CrewResearchNote(BaseModel):
    product_name: str
    verified_facts: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    missing_info: list[str] = Field(default_factory=list)


class CrewContentDraft(BaseModel):
    listing_title: str = ""
    listing_description: str = ""
    ad_A: str = ""
    ad_B: str = ""
    platform_count: int = 0
    has_visual_brief: bool = False
    has_video_storyboard: bool = False


class CrewReviewResult(BaseModel):
    passed: bool = True
    unsupported_claims: list[str] = Field(default_factory=list)
    review_notes: list[str] = Field(default_factory=list)


class CrewOutputSchema(BaseModel):
    """Final Pydantic schema returned by CrewAI node back to LangGraph State."""

    execution_mode: str = Field(
        default="crewai_live",
        description="crewai_live nếu gọi CrewAI + LLM thật, offline_structured_fallback nếu chưa cấu hình API key.",
    )
    agents_run: list[str] = Field(default_factory=list)
    research: CrewResearchNote
    draft: CrewContentDraft
    review: CrewReviewResult
    raw_result: dict = Field(default_factory=dict)
