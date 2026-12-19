"""Sub-agent 2: Copywriter Agent (A/B Creative Studio + Multi-Platform Adaptation)."""

from __future__ import annotations

from typing import Any

from services.content_optimization.platform_adapter import (
    adapt_for_platforms,
    build_campaign_plan,
)
from services.product_data.catalog import format_vnd


def run_copywriter(
    *,
    case_id: str,
    product_title: str,
    offer: dict[str, Any],
    pricing: dict[str, Any],
    product_desc_res: dict[str, Any],
    audience: str,
    brief: str,
    brand_dna: dict[str, Any],
    effective_stock: int,
    platforms: list[str] | None = None,
    campaign_objective: str = "",
    locale: str = "vi-VN",
    include_campaign_plan: bool = False,
) -> dict[str, Any]:
    attrs_text = product_desc_res["attributes_summary"]
    seller = offer.get("seller", "GH-01")
    offer_id = offer.get("id", "")
    dest = pricing["destination"]
    item_vnd = pricing["item_vnd"]
    ship_vnd = pricing["shipping_vnd"]
    total_vnd = pricing["computed_delivered_vnd"]
    brand_id = brand_dna.get("brand_id", "nefer-standard")
    brand_name = brand_dna.get("name", "Nefer Commerce")
    preferred = brand_dna.get("preferred_vocabulary") or []
    pref_phrase = preferred[0] if preferred else "phù hợp"

    if effective_stock <= 0:
        stock_tail = "Sản phẩm hiện tạm hết hàng — theo dõi gian hàng để nhận thông báo khi mở bán lại."
    else:
        stock_tail = f"Hiện còn {effective_stock} sản phẩm tại gian {seller}."

    # Style framing driven by Brand DNA without altering a single product fact
    if brand_id == "nefer-minimal":
        ad_a = (
            f"[{brand_name}] {product_title} ({attrs_text}) — lựa chọn tinh gọn, {pref_phrase} "
            f"cho {audience.lower()}. {stock_tail}"
        )
        ad_b = (
            f"[{brand_name}] Rõ ràng từng chi phí: {product_title} giá {format_vnd(item_vnd)}, "
            f"phí giao đến {dest} là {format_vnd(ship_vnd)}, tổng {format_vnd(total_vnd)}. {stock_tail}"
        )
    elif brand_id == "nefer-vibrant":
        ad_a = (
            f"[{brand_name}] Chuẩn gu cho {audience.lower()}! Khám phá {product_title.lower()} "
            f"với {attrs_text} — gọn nhẹ, dễ dùng mỗi ngày. {stock_tail}"
        )
        ad_b = (
            f"[{brand_name}] Giá minh bạch khỏi đoán: {product_title} {format_vnd(item_vnd)} + "
            f"ship đến {dest} {format_vnd(ship_vnd)} = trọn gói {format_vnd(total_vnd)}. {stock_tail}"
        )
    elif brand_id == "nefer-luxury":
        ad_a = (
            f"[{brand_name}] Trải nghiệm hoàn thiện chỉn chu cùng {product_title} ({attrs_text}), "
            f"thiết kế chọn lọc dành riêng cho {audience.lower()}. {stock_tail}"
        )
        ad_b = (
            f"[{brand_name}] Minh bạch giá trị giao nhận đến {dest}: {product_title} niêm yết {format_vnd(item_vnd)}, "
            f"phí vận chuyển {format_vnd(ship_vnd)}, tổng thanh toán {format_vnd(total_vnd)}. {stock_tail}"
        )
    else:
        ad_a = (
            f"Khám phá {product_title.lower()} ({attrs_text}) {pref_phrase} cho {audience.lower()}. "
            f"{stock_tail}"
        )
        ad_b = (
            f"{product_title} ({offer_id} - {seller}) giá {format_vnd(item_vnd)}. "
            f"Phí giao đến {dest} là {format_vnd(ship_vnd)}, tổng {format_vnd(total_vnd)}. {stock_tail}"
        )

    ab_rationale = {
        "difference": "Mẫu A nhấn mạnh thuộc tính sản phẩm và mức độ phù hợp với nhu cầu hằng ngày; Mẫu B minh bạch hóa giá hàng + phí giao theo vùng nhận ngay trong câu đầu.",
        "version_A_target": f"Nhóm {audience} quan tâm thông số/chất liệu/kích thước trước khi xem giá.",
        "version_B_target": f"Nhóm {audience} nhạy cảm chi phí giao nhận đến {dest} và muốn biết tổng tiền ngay.",
        "hypothesis": "Kiểm thử liệu minh bạch tổng giá giao (Mẫu B) có giảm tỷ lệ thoát ở bước thanh toán so với nhấn thuộc tính (Mẫu A) trên cùng tệp khách và cùng mức tồn kho.",
        "winner_declared": False,
        "note": "Chưa kết luận mẫu nào hiệu quả hơn khi chưa có dữ liệu lượt xem và đơn hàng thực tế.",
    }

    target_platforms = platforms or ["TikTok", "Facebook", "Instagram", "Shopee"]
    platform_versions = adapt_for_platforms(
        product_title=product_title,
        seller=seller,
        offer_id=offer_id,
        attributes_text=attrs_text,
        item_vnd=item_vnd,
        shipping_vnd=ship_vnd,
        delivered_vnd=total_vnd,
        destination=dest,
        stock=effective_stock,
        audience=audience,
        brand_dna=brand_dna,
        platforms=target_platforms,
        locale=locale,
    )

    campaign_plan = (
        build_campaign_plan(
            product_title=product_title,
            offer_id=offer_id,
            campaign_objective=campaign_objective or brief,
            brand_dna=brand_dna,
            platforms=target_platforms,
            stock=effective_stock,
        )
        if include_campaign_plan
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
        "evidence": ["product_title", "offers[matched].attributes", "offers[matched].delivered_vnd", "audience"],
    }
