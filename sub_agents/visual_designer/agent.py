"""Sub-agent 3: Visual Designer Agent grounded in unified ProductContext."""

from __future__ import annotations

from typing import Any

from services.asset_generation.visual_asset_service import (
    get_image_provider_status,
    render_wireframe_preview_base64,
)
from services.product_data.catalog import format_vnd
from shared.schemas.product_context import ProductContext, UserConstraints


def run_visual_designer(
    *,
    case_id: str,
    context: ProductContext,
    constraints: UserConstraints,
    attributes_summary: str,
    llm_output: dict[str, Any] | None = None,
    aspect_ratio: str = "1:1 (Ảnh vuông gian hàng)",
) -> dict[str, Any]:
    offer_id = str(context.source_metadata.get("offer_id") or context.product_id)
    seller = str(context.source_metadata.get("seller") or "GH-01")
    brand_dna = context.brand_profile
    brand_name = brand_dna.get("name", "Nefer Commerce")
    brand_id = brand_dna.get("brand_id", "nefer-standard")

    palette_map = {
        "nefer-minimal": ["#F5F5F4", "#1C1917", "#64748B"],
        "nefer-vibrant": ["#FFFBEB", "#0F172A", "#F97316"],
        "nefer-luxury": ["#FAF7F2", "#1E1B18", "#B45309"],
        "nefer-standard": ["#F8FAFC", "#0F172A", "#2563EB"],
    }
    palette = palette_map.get(brand_id, palette_map["nefer-standard"])

    promo_allowed = context.promotion_policy.effective_allowed and constraints.mention_promotion
    promo_policy = (
        f"Được phép gắn nhãn khuyến mãi đã duyệt ({context.promotion_policy.promotion_id})."
        if promo_allowed
        else "KHÔNG hiển thị nhãn giảm giá, voucher hay tag khuyến mãi."
    )

    st = context.stock_information
    pr = context.pricing_information
    ship = context.shipping_information
    if st.stock_status in ("out_of_stock", "variant_unresolved"):
        stock_badge = "Trạng thái: Tạm hết hàng — không hiển thị nút Mua ngay"
    elif constraints.mention_price and pr.delivered_vnd is not None and ship.fee_status == "known":
        stock_badge = f"Tổng giao {ship.destination}: {format_vnd(pr.delivered_vnd)}"
    elif constraints.mention_price and pr.item_vnd is not None:
        stock_badge = f"Giá sản phẩm: {format_vnd(pr.item_vnd)}"
    else:
        stock_badge = attributes_summary

    text_overlay = [
        f"{context.product_name} ({offer_id} - {seller})",
        attributes_summary,
        stock_badge,
    ]

    llm_concept = (llm_output or {}).get("visual_concept")
    llm_prompt = (llm_output or {}).get("image_prompt")
    image_prompt = str(
        llm_prompt
        or (
            f"Clean e-commerce studio product visual, {aspect_ratio} composition for {context.product_name} ({attributes_summary}), "
            f"brand aesthetic '{brand_dna.get('tone_of_voice', 'clean minimalist')}', palette {', '.join(palette)}, "
            f"soft natural studio lighting, sharp focus on product texture, NO discount stickers, NO fake badges."
        )
    )

    ratio_key = "1:1"
    for rk in ("4:5", "9:16", "16:9", "1:1"):
        if rk in aspect_ratio:
            ratio_key = rk
            break

    provider_status = get_image_provider_status()
    wireframe = render_wireframe_preview_base64(
        product_title=context.product_name,
        offer_id=offer_id,
        seller=seller,
        overlay_lines=text_overlay,
        palette=palette,
        aspect_ratio_key=ratio_key,
    )

    visual_brief = {
        "asset_status": provider_status["mode"],
        "status_note": provider_status["note"],
        "aspect_ratio": aspect_ratio,
        "concept": str(llm_concept or f"Bố cục {aspect_ratio} phong cách {brand_name} làm nổi bật đúng biến thể '{attributes_summary}'."),
        "layout": {
            "top_zone": f"Nhãn gian hàng {seller} / mã {offer_id} (10% trên)",
            "center_focal": f"Ảnh sản phẩm {context.product_name} chiếm 60% khung hình, nền sạch sáng",
            "bottom_bar": "Thanh thông số xác thực (25% dưới cùng)",
        },
        "color_palette": palette,
        "visual_hierarchy": [
            "1. Hình ảnh sản phẩm thật đúng màu/quy cách",
            "2. Tên sản phẩm + thuộc tính cốt lõi",
            "3. Thông tin giá/tồn kho hợp lệ",
        ],
        "text_overlay": text_overlay,
        "design_direction": f"Phong cách {brand_name}. {promo_policy}",
        "asset_requirements": [
            f"Ảnh gốc sản phẩm {context.product_name} đúng biến thể {st.selected_variant_id or offer_id}",
            "Định dạng PNG/JPG độ phân giải cao, nền tách sạch",
            promo_policy,
        ],
    }

    return {
        "sub_agent": "Visual Designer",
        "case_id": case_id,
        "status": "completed",
        "visual_brief": visual_brief,
        "image_prompt": image_prompt,
        "generated_asset": wireframe,
        "evidence": ["ProductContext.attributes", "ProductContext.promotion_policy", "ProductContext.stock_information"],
    }
