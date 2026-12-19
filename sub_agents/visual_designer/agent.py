"""Sub-agent 3: Visual Designer Agent."""

from __future__ import annotations

from typing import Any

from services.asset_generation.visual_asset_service import (
    get_image_provider_status,
    render_wireframe_preview_base64,
)
from services.product_data.catalog import format_vnd


def run_visual_designer(
    *,
    case_id: str,
    product_title: str,
    offer: dict[str, Any],
    attributes_summary: str,
    pricing: dict[str, Any],
    effective_stock: int,
    discount_authorized: bool,
    brand_dna: dict[str, Any],
    aspect_ratio: str = "1:1 (Ảnh vuông gian hàng)",
) -> dict[str, Any]:
    offer_id = offer.get("id", "")
    seller = offer.get("seller", "GH-01")
    brand_name = brand_dna.get("name", "Nefer Commerce")
    brand_id = brand_dna.get("brand_id", "nefer-standard")

    palette_map = {
        "nefer-minimal": ["#F5F5F4", "#1C1917", "#64748B"],
        "nefer-vibrant": ["#FFFBEB", "#0F172A", "#F97316"],
        "nefer-luxury": ["#FAF7F2", "#1E1B18", "#B45309"],
        "nefer-standard": ["#F8FAFC", "#0F172A", "#2563EB"],
    }
    palette = palette_map.get(brand_id, palette_map["nefer-standard"])

    promo_policy = (
        "Được phép gắn nhãn khuyến mãi đã phê duyệt."
        if discount_authorized
        else "KHÔNG hiển thị nhãn giảm giá, voucher hay tag khuyến mãi (discount_authorized = false)."
    )
    stock_badge = (
        f"Tổng giao {pricing['destination']}: {format_vnd(pricing['computed_delivered_vnd'])}"
        if effective_stock > 0
        else "Trạng thái: Tạm hết hàng — không hiển thị nút Mua ngay"
    )

    text_overlay = [
        f"{product_title} ({offer_id} - {seller})",
        attributes_summary,
        stock_badge,
    ]

    image_prompt = (
        f"Clean e-commerce studio product visual, square 1:1 composition for {product_title} ({attributes_summary}), "
        f"brand aesthetic '{brand_dna.get('tone_of_voice', 'clean minimalist')}', palette {', '.join(palette)}, "
        f"soft natural studio lighting, sharp focus on product texture, clean negative space at bottom for typography, "
        f"NO discount stickers, NO fake badges, NO unverified seals."
    )

    ratio_key = "1:1"
    for rk in ("4:5", "9:16", "16:9", "1:1"):
        if rk in aspect_ratio:
            ratio_key = rk
            break

    provider_status = get_image_provider_status()
    wireframe = render_wireframe_preview_base64(
        product_title=product_title,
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
        "concept": f"Bố cục ảnh vuông {brand_name} làm nổi bật đúng biến thể '{attributes_summary}' và chi phí minh bạch.",
        "layout": {
            "top_zone": f"Nhãn gian hàng {seller} / mã {offer_id} (góc trên trái, gọn 10% chiều cao)",
            "center_focal": f"Ảnh sản phẩm {product_title} chiếm 60% khung hình, nền sạch sáng",
            "bottom_bar": "Thanh thông số xác thực + tổng giá giao đến vùng nhận (25% dưới cùng)",
        },
        "color_palette": palette,
        "visual_hierarchy": [
            "1. Hình ảnh sản phẩm thật đúng màu/quy cách",
            "2. Tên sản phẩm + thuộc tính cốt lõi",
            "3. Giá hàng & tổng giao theo vùng nhận",
        ],
        "text_overlay": text_overlay,
        "design_direction": f"Phong cách {brand_name}. {promo_policy}",
        "asset_requirements": [
            f"Ảnh gốc sản phẩm {product_title} đúng biến thể {offer_id}",
            "Định dạng PNG/JPG tối thiểu 1080x1080px, nền tách sạch",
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
        "evidence": ["product_title", "offers[matched].attributes", "offers[matched].delivered_vnd", "discount_authorized"],
    }
