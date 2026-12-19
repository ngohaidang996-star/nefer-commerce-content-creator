"""Input normalization and validation schema for Content Creator Agent."""

from __future__ import annotations

import os
from typing import Any

from services.content_optimization.platform_adapter import SUPPORTED_PLATFORMS


def normalize_input_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize both strict handbook payload (case_id, request, data) and studio UI payload."""
    case_id = str(payload.get("case_id") or "CASE-NEW").strip()
    request_text = str(payload.get("request") or "").strip()
    data = dict(payload.get("data") or {})

    # Allow top-level overrides in studio mode
    for key in (
        "offer_id",
        "product_title",
        "category",
        "product_attributes",
        "audience",
        "brand_profile",
        "brand_voice",
        "campaign_objective",
        "platform",
        "platforms",
        "content_format",
        "budget_constraints",
        "promotion_authorization",
        "stock_available",
        "verified_sources",
        "user_constraints",
        "verified_origin",
        "verified_ranking",
        "discount_authorized",
        "offers",
        "brief",
    ):
        if key in payload and payload[key] is not None and key not in data:
            data[key] = payload[key]

    if "promotion_authorization" in data and "discount_authorized" not in data:
        data["discount_authorized"] = bool(data["promotion_authorization"])

    raw_platforms = payload.get("platforms") or data.get("platforms") or payload.get("platform") or data.get("platform")
    if isinstance(raw_platforms, str):
        platforms = [p.strip() for p in raw_platforms.split(",") if p.strip()]
    elif isinstance(raw_platforms, list):
        platforms = [str(p).strip() for p in raw_platforms if str(p).strip()]
    else:
        platforms = []

    platforms = [p for p in platforms if p in SUPPORTED_PLATFORMS] or []

    return {
        "case_id": case_id,
        "request": request_text,
        "data": data,
        "brand_id": payload.get("brand_id") or data.get("brand_profile") or "nefer-standard",
        "platforms": platforms,
        "campaign_objective": payload.get("campaign_objective") or data.get("campaign_objective") or "",
        "locale": payload.get("locale") or "vi-VN",
        "video_duration_sec": int(payload.get("video_duration_sec") or 15),
        "visual_aspect_ratio": str(payload.get("visual_aspect_ratio") or "1:1 (Ảnh vuông gian hàng)"),
        "include_visual": bool(payload.get("include_visual", False)),
        "include_video": bool(payload.get("include_video", False)),
        "include_campaign_plan": bool(payload.get("include_campaign_plan", False)),
        "use_hub": bool(payload.get("use_hub", True)),
        "use_llm": bool(payload.get("use_llm", os.environ.get("NEFER_FAST_TEST") != "1")),
        "require_llm": bool(payload.get("require_llm", False)),
        "session_id": str(payload.get("session_id") or f"nefer-{case_id}"),
    }
