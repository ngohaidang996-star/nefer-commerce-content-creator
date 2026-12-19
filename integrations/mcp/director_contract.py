"""Nefer Director and Risk & Compliance handoff packet builder."""

from __future__ import annotations

from typing import Any

from shared.schemas.contracts import utc_now_iso


def build_risk_compliance_handoff(response: dict[str, Any]) -> dict[str, Any]:
    out = response.get("output", {})
    return {
        "handoff_version": "nefer-commerce-v1",
        "from_agent": response.get("agent", "Content Creator Agent"),
        "to_agent": response.get("handoff_to") or "Risk & Compliance",
        "case_id": response.get("case_id"),
        "status": response.get("status"),
        "timestamp": utc_now_iso(),
        "artifacts": {
            "listing_title": out.get("listing_title"),
            "listing_description": out.get("listing_description"),
            "ad_A": out.get("ad_A"),
            "ad_B": out.get("ad_B"),
            "platform_versions": out.get("platform_versions", []),
            "visual_brief": out.get("visual_brief"),
            "video_storyboard": out.get("video_storyboard"),
        },
        "audit_packet": {
            "evidence": response.get("evidence", []),
            "claims_and_sources": out.get("claims_and_sources", []),
            "blocked_claims": out.get("blocked_claims", []),
            "quality_assessment": out.get("quality_assessment"),
        },
        "publish_authorization": "human_approval_required",
    }
