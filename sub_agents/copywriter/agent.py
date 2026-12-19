"""Sub-agent 2: Copywriter Agent grounded in unified ProductContext and UserConstraints."""

from __future__ import annotations

from typing import Any

from services.content_optimization.platform_adapter import (
    adapt_for_platforms,
    build_campaign_plan,
)
from shared.schemas.product_context import ProductContext, UserConstraints


def run_copywriter(
    *,
    case_id: str,
    context: ProductContext,
    constraints: UserConstraints,
    product_desc_res: dict[str, Any],
    llm_output: dict[str, Any],
    audience: str,
    brief: str,
    platforms: list[str] | None = None,
    campaign_objective: str = "",
    locale: str = "vi-VN",
    include_campaign_plan: bool = False,
) -> dict[str, Any]:
    ad_a = str(llm_output.get("ad_A") or product_desc_res["listing_description"])
    ad_b = str(llm_output.get("ad_B") or ad_a)
    hypothesis = str(
        llm_output.get("ab_hypothesis")
        or "So sánh Mẫu A (nhấn mạnh thuộc tính sản phẩm) với Mẫu B (thông tin giao nhận/tồn kho xác thực)."
    )

    ab_rationale = {
        "difference": "Mẫu A và Mẫu B được sinh từ cùng ProductContext đã đối chiếu.",
        "version_A_target": f"Nhóm {audience} quan tâm thuộc tính sản phẩm.",
        "version_B_target": f"Nhóm {audience} quan tâm chi phí/tồn kho hoặc biến thể thông điệp.",
        "hypothesis": hypothesis,
        "winner_declared": False,
        "note": "Chưa kết luận mẫu nào thắng khi chưa có dữ liệu thử nghiệm thực tế.",
    }

    # Skip verbose multi-platform cards when strict short/plain-text constraint is active
    platform_versions: list[dict[str, Any]] = []
    target_platforms = platforms or ["TikTok", "Facebook", "Instagram", "Shopee"]
    pr = context.pricing_information
    ship = context.shipping_information
    st = context.stock_information
    if (
        constraints.max_words is None
        and constraints.mention_price
        and pr.item_vnd is not None
        and ship.fee_status == "known"
        and pr.delivered_vnd is not None
    ):
        platform_versions = adapt_for_platforms(
            product_title=context.product_name,
            seller=str(context.source_metadata.get("seller") or "GH-01"),
            offer_id=str(context.source_metadata.get("offer_id") or context.product_id),
            attributes_text=product_desc_res["attributes_summary"],
            item_vnd=pr.item_vnd,
            shipping_vnd=ship.fee_amount or 0,
            delivered_vnd=pr.delivered_vnd,
            destination=ship.destination,
            stock=st.selected_variant_available or 0,
            audience=audience,
            brand_dna=context.brand_profile,
            platforms=target_platforms,
            locale=locale,
        )

    campaign_plan = (
        build_campaign_plan(
            product_title=context.product_name,
            offer_id=str(context.source_metadata.get("offer_id") or context.product_id),
            campaign_objective=campaign_objective or brief,
            brand_dna=context.brand_profile,
            platforms=target_platforms,
            stock=st.selected_variant_available or 0,
        )
        if include_campaign_plan and constraints.max_words is None
        else None
    )

    return {
        "sub_agent": "Copywriter",
        "case_id": case_id,
        "status": "completed",
        "ad_A": ad_a,
        "ad_B": ad_b,
        "ab_rationale": ab_rationale,
        "platform_versions": platform_versions,
        "campaign_plan": campaign_plan,
        "evidence": ["ProductContext.attributes", "ProductContext.stock_information", "UserConstraints"],
    }
