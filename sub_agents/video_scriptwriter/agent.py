"""Sub-agent 4: Video Scriptwriter Agent grounded in unified ProductContext."""

from __future__ import annotations

from typing import Any

from services.product_data.catalog import format_vnd
from shared.schemas.product_context import ProductContext, UserConstraints


def run_video_scriptwriter(
    *,
    case_id: str,
    context: ProductContext,
    constraints: UserConstraints,
    attributes_summary: str,
    audience: str,
    llm_output: dict[str, Any] | None = None,
    duration_sec: int = 15,
) -> dict[str, Any]:
    offer_id = str(context.source_metadata.get("offer_id") or context.product_id)
    seller = str(context.source_metadata.get("seller") or "GH-01")
    st = context.stock_information
    pr = context.pricing_information
    ship = context.shipping_information
    brand_name = context.brand_profile.get("name", "Nefer Commerce")
    promo_displayed = bool(context.promotion_policy.effective_allowed and constraints.mention_promotion)

    cta = (
        f"Xem chi tiết biến thể {st.selected_variant_id or offer_id} tại gian {seller}."
        if st.stock_status == "in_stock"
        else "Sản phẩm tạm hết hàng — theo dõi gian hàng để nhận cập nhật nhập kho mới nhất."
    )

    if duration_sec not in (15, 30, 60):
        duration_sec = 15

    llm_scenes = (llm_output or {}).get("video_scenes")
    if isinstance(llm_scenes, list) and len(llm_scenes) > 0 and sum(int(s.get("duration_sec", 0)) for s in llm_scenes) == duration_sec:
        scenes = llm_scenes
        hook = str((llm_output or {}).get("video_hook") or scenes[0].get("voice_over", ""))
    elif duration_sec == 15:
        price_vo = ""
        price_txt = f"{context.product_name} ({offer_id})"
        if constraints.mention_price and pr.delivered_vnd is not None and ship.fee_status == "known":
            price_vo = (
                f"Giá hàng {format_vnd(pr.item_vnd or 0)}, phí giao đến {ship.destination} {format_vnd(ship.fee_amount or 0)}, "
                f"tổng {format_vnd(pr.delivered_vnd)}. "
            )
            price_txt = f"Tổng giao {ship.destination}: {format_vnd(pr.delivered_vnd)}" if st.stock_status == "in_stock" else "Tạm hết hàng — Cập nhật tồn kho"
        scenes = [
            {
                "scene": 1,
                "duration_sec": 4,
                "shot_type": "Medium Close-up (Góc trung cận)",
                "visual_direction": f"Mở khung hình giới thiệu {context.product_name} trong bối cảnh {audience.lower()}.",
                "voice_over": f"Tìm {context.product_name.lower()} cho {audience.lower()}?",
                "on_screen_text": f"{context.product_name} | {brand_name}",
            },
            {
                "scene": 2,
                "duration_sec": 6,
                "shot_type": "Macro / Detail Pan (Cận cảnh thông số)",
                "visual_direction": f"Lia chậm làm rõ chi tiết: {attributes_summary}. Không gắn tem khuyến mãi.",
                "voice_over": f"Chào bán {offer_id} của gian {seller} có {attributes_summary}.",
                "on_screen_text": f"{attributes_summary} ({offer_id})",
            },
            {
                "scene": 3,
                "duration_sec": 5,
                "shot_type": "Product Hero + Info Card",
                "visual_direction": "Hiển thị sản phẩm cùng thông tin giao nhận hợp lệ và trạng thái tồn kho.",
                "voice_over": f"{price_vo}{cta}",
                "on_screen_text": price_txt,
            },
        ]
        hook = scenes[0]["voice_over"]
    else:
        scenes = [
            {
                "scene": 1,
                "duration_sec": duration_sec // 3,
                "shot_type": "Establishing Hook",
                "visual_direction": f"Giới thiệu bối cảnh sử dụng {context.product_name} cho {audience.lower()}.",
                "voice_over": f"Chọn {context.product_name.lower()} đúng biến thể {attributes_summary}.",
                "on_screen_text": f"{context.product_name} | {brand_name}",
            },
            {
                "scene": 2,
                "duration_sec": duration_sec // 3,
                "shot_type": "Detail Close-up",
                "visual_direction": f"Cận cảnh thuộc tính: {attributes_summary}.",
                "voice_over": f"Phiên bản {st.selected_variant_id or offer_id} xác nhận {attributes_summary}.",
                "on_screen_text": attributes_summary,
            },
            {
                "scene": 3,
                "duration_sec": duration_sec - 2 * (duration_sec // 3),
                "shot_type": "Hero End-card",
                "visual_direction": "Khung kết hợp lệ theo tồn kho và chính sách.",
                "voice_over": cta,
                "on_screen_text": cta,
            },
        ]
        hook = scenes[0]["voice_over"]

    total_sec = sum(int(s["duration_sec"]) for s in scenes)
    return {
        "sub_agent": "Video Scriptwriter",
        "case_id": case_id,
        "status": "completed",
        "storyboard": {
            "concept": f"Video {total_sec}s giới thiệu {context.product_name} ({offer_id}) chuẩn dữ kiện ProductContext.",
            "hook": hook,
            "scenes": scenes,
            "cta": cta,
            "total_duration_sec": total_sec,
            "promotion_displayed": promo_displayed,
        },
        "evidence": ["ProductContext.attributes", "ProductContext.stock_information", "ProductContext.shipping_information"],
    }
