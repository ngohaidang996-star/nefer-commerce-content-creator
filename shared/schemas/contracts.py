"""Shared data contracts and schemas for NEFER CONTENT INTELLIGENCE."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

VALID_STATUSES = (
    "draft",
    "needs_data",
    "needs_approval",
    "escalate",
    "blocked",
    "validation_failed",
    "model_unavailable",
    "invalid_constraints",
)

VERIFICATION_LEVELS = (
    "verified_data",
    "user_provided",
    "external_research",
    "simulated_data",
    "unverified_claims",
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class ProvenanceRecord:
    field_path: str
    value: Any
    source: str
    source_url: str | None = None
    timestamp: str = field(default_factory=utc_now_iso)
    data_version: str = "1.0"
    verification_status: str = "user_provided"
    confidence: float = 1.0
    related_product: str | None = None
    related_offer: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class OfferSummary:
    offer_id: str
    seller: str
    category: str
    sku: str
    attributes: dict[str, Any]
    item_vnd: int
    shipping_vnd: int
    delivered_vnd: int
    computed_delivered_vnd: int
    price_consistent: bool
    stock: int
    destination: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ContentCreatorResponse:
    case_id: str
    agent: str = "Content Creator Agent"
    status: str = "draft"
    decision: str = ""
    evidence: list[str] = field(default_factory=list)
    handoff_to: str | None = "Risk & Compliance"
    output: dict[str, Any] = field(default_factory=dict)
    trace: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        if self.status not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {self.status}")
        return {
            "case_id": self.case_id,
            "agent": self.agent,
            "status": self.status,
            "decision": self.decision,
            "evidence": self.evidence,
            "handoff_to": self.handoff_to,
            "output": self.output,
            "trace": self.trace,
        }


def default_output_payload() -> dict[str, Any]:
    return {
        "listing_title": None,
        "listing_description": None,
        "ad_A": None,
        "ad_B": None,
        "ab_rationale": None,
        "platform_versions": [],
        "visual_brief": None,
        "image_prompt": None,
        "generated_asset": None,
        "video_storyboard": None,
        "storyboard": None,
        "campaign_plan": None,
        "claims_and_sources": [],
        "blocked_claims": [],
        "quality_assessment": None,
    }
