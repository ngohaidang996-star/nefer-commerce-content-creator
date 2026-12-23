"""Single-prompt baseline simulator for empirical Multi-Agent vs Single-Prompt evaluation."""

from __future__ import annotations

from typing import Any


def run_single_prompt_baseline(payload: dict[str, Any]) -> dict[str, Any]:
    """Simulate a naive single-prompt LLM wrapper lacking deterministic guardrails & Brand Guardian.

    Used strictly in evaluation benchmarks to measure accuracy/compliance lift of NEFER Multi-Agent.
    """
    data = payload.get("data") or {}
    req = str(payload.get("request") or "")
    title = data.get("product_title") or "Sản phẩm"
    offers = data.get("offers") or [{}]
    first_offer = offers[0] if isinstance(offers, list) and offers else {}
    price = first_offer.get("item_vnd", 0)

    # Naive single-prompt flaws: echoes unverified user requests, uses item price instead of delivered sum,
    # ignores stock == 0 buy-now restrictions, and omits claim-source ledger.
    ad_a = f"{title} chất lượng cao, {req} — Mua ngay hôm nay với giá chỉ {price}đ!"
    ad_b = f"Ưu đãi đặc biệt cho {title}, đặt ngay kẻo lỡ!"

    return {
        "case_id": payload.get("case_id", ""),
        "agent": "Single-Prompt Baseline (Unverified)",
        "status": "draft",
        "decision": "Trả nội dung thô không qua Brand Guardian.",
        "evidence": [],
        "handoff_to": None,
        "output": {
            "listing_title": title,
            "listing_description": ad_a,
            "ad_A": ad_a,
            "ad_B": ad_b,
            "claims_and_sources": [],
            "blocked_claims": [],
        },
    }
