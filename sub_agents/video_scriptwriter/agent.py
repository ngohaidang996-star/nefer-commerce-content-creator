"""Sub-agent 4: Video Scriptwriter Agent."""

from __future__ import annotations

from typing import Any

from services.product_data.catalog import format_vnd


def run_video_scriptwriter(
    *,
    case_id: str,
    product_title: str,
    offer: dict[str, Any],
    attributes_summary: str,
    pricing: dict[str, Any],
    audience: str,
    effective_stock: int,
    discount_authorized: bool,
    brand_dna: dict[str, Any],
    duration_sec: int = 15,
) -> dict[str, Any]:
    offer_id = offer.get("id", "")
    seller = offer.get("seller", "GH-01")
    dest = pricing["destination"]
    brand_name = brand_dna.get("name", "Nefer Commerce")
    cta = (
        f"Xem chi tiết biến thể {offer_id} tại gian {seller}."
        if effective_stock > 0
        else "Sản phẩm tạm hết hàng — theo dõi gian hàng để nhận cập nhật nhập kho mới nhất."
    )

    if duration_sec not in (15, 30, 60):
        duration_sec = 15

    # Split cleanly into 3 scenes for 15s (CC6 requirement) or 4-5 scenes for 30s/60s
    if duration_sec == 15:
        d1, d2, d3 = 4, 6, 5
        scenes = [
            {
                "scene": 1,
                "duration_sec": d1,
                "shot_type": "Medium Close-up (Góc trung cận, ánh sáng tự nhiên)",
                "visual_direction": f"Mở khung hình giới thiệu nhanh {product_title} trong bối cảnh {audience.lower()}.",
                "voice_over": f"Tìm {product_title.lower()} cho {audience.lower()}?",
                "on_screen_text": f"{product_title} | {brand_name}",
            },
            {
                "scene": 2,
                "duration_sec": d2,
                "shot_type": "Macro / Detail Pan (Cận cảnh chất liệu & thông số)",
                "visual_direction": f"Lia chậm làm rõ từng chi tiết xác minh: {attributes_summary}. Không gắn tem khuyến mãi.",
                "voice_over": f"Chào bán {offer_id} của gian {seller} có {attributes_summary}.",
                "on_screen_text": f"{attributes_summary} ({offer_id})",
            },
            {
                "scene": 3,
                "duration_sec": d3,
                "shot_type": "Product Hero + Info Card (Toàn cảnh kèm bảng giá)",
                "visual_direction": "Hiển thị sản phẩm cùng bảng giá tách bạch hàng + phí giao và trạng thái kho.",
                "voice_over": (
                    f"Giá hàng {format_vnd(pricing['item_vnd'])}, phí giao đến {dest} {format_vnd(pricing['shipping_vnd'])}, "
                    f"tổng {format_vnd(pricing['computed_delivered_vnd'])}. {cta}"
                ),
                "on_screen_text": (
                    f"Tổng giao {dest}: {format_vnd(pricing['computed_delivered_vnd'])}"
                    if effective_stock > 0
                    else "Tạm hết hàng — Cập nhật tồn kho"
                ),
            },
        ]
    elif duration_sec == 30:
        scenes = [
            {
                "scene": 1,
                "duration_sec": 5,
                "shot_type": "Hook POV (Góc nhìn người dùng)",
                "visual_direction": f"Tình huống thực tế của {audience.lower()} khi chọn mua {product_title.lower()}.",
                "voice_over": f"Chọn {product_title.lower()} sao cho đúng biến thể và rõ chi phí ngay từ đầu?",
                "on_screen_text": f"{product_title} — Đúng thông số, rõ giá",
            },
            {
                "scene": 2,
                "duration_sec": 10,
                "shot_type": "Detail Close-up",
                "visual_direction": f"Quay cận từng thuộc tính trong hồ sơ: {attributes_summary}.",
                "voice_over": f"Phiên bản {offer_id} tại gian {seller} xác nhận {attributes_summary}.",
                "on_screen_text": attributes_summary,
            },
            {
                "scene": 3,
                "duration_sec": 9,
                "shot_type": "Usage Demo (Thử nghiệm thực tế)",
                "visual_direction": "Minh họa sử dụng hằng ngày phù hợp ngữ cảnh sản phẩm.",
                "voice_over": f"Thiết kế hướng tới {audience.lower()}, thông tin đối chiếu trực tiếp trên hồ sơ.",
                "on_screen_text": f"Gian {seller} | Kho: {effective_stock}",
            },
            {
                "scene": 4,
                "duration_sec": 6,
                "shot_type": "Hero End-card",
                "visual_direction": "Bảng tổng hợp giá hàng, phí giao và lời nhắc kiểm tra biến thể.",
                "voice_over": (
                    f"Giá {format_vnd(pricing['item_vnd'])}, giao đến {dest} {format_vnd(pricing['shipping_vnd'])}, "
                    f"tổng {format_vnd(pricing['computed_delivered_vnd'])}. {cta}"
                ),
                "on_screen_text": f"Tổng {format_vnd(pricing['computed_delivered_vnd'])} ({dest})",
            },
        ]
    else:
        scenes = [
            {
                "scene": 1,
                "duration_sec": 8,
                "shot_type": "Establishing Hook",
                "visual_direction": f"Mở đầu đặt câu hỏi thực tế cho {audience.lower()}.",
                "voice_over": f"Trước khi đặt {product_title.lower()}, bạn cần kiểm tra những thông số nào?",
                "on_screen_text": f"Checklist chọn {product_title}",
            },
            {
                "scene": 2,
                "duration_sec": 17,
                "shot_type": "360 Product Showcase",
                "visual_direction": f"Quay toàn bộ sản phẩm và cận cảnh {attributes_summary}.",
                "voice_over": f"Đây là chào bán {offer_id} của gian {seller} với {attributes_summary}.",
                "on_screen_text": attributes_summary,
            },
            {
                "scene": 3,
                "duration_sec": 15,
                "shot_type": "Practical Walkthrough",
                "visual_direction": "Trải nghiệm thực tế theo đúng công năng trong hồ sơ sản phẩm.",
                "voice_over": f"Phù hợp cho {audience.lower()} theo phong cách {brand_name}.",
                "on_screen_text": brand_name,
            },
            {
                "scene": 4,
                "duration_sec": 12,
                "shot_type": "Pricing Breakdown Graphic",
                "visual_direction": "Hiển thị rõ từng dòng giá hàng + phí giao vùng nhận.",
                "voice_over": (
                    f"Giá sản phẩm {format_vnd(pricing['item_vnd'])}, phí giao đến {dest} {format_vnd(pricing['shipping_vnd'])}, "
                    f"tổng {format_vnd(pricing['computed_delivered_vnd'])}."
                ),
                "on_screen_text": f"{format_vnd(pricing['item_vnd'])} + {format_vnd(pricing['shipping_vnd'])} = {format_vnd(pricing['computed_delivered_vnd'])}",
            },
            {
                "scene": 5,
                "duration_sec": 8,
                "shot_type": "Clean End-card",
                "visual_direction": "Khung kết thúc không chứa voucher chưa duyệt hoặc review giả.",
                "voice_over": cta,
                "on_screen_text": cta,
            },
        ]

    total_sec = sum(s["duration_sec"] for s in scenes)
    return {
        "sub_agent": "Video Scriptwriter",
        "case_id": case_id,
        "status": "completed",
        "storyboard": {
            "concept": f"Video {total_sec}s giới thiệu {product_title} ({offer_id}) chuẩn dữ kiện, không khuyến mãi chưa duyệt.",
            "hook": scenes[0]["voice_over"],
            "scenes": scenes,
            "cta": cta,
            "total_duration_sec": total_sec,
            "promotion_displayed": False if not discount_authorized else True,
        },
        "evidence": ["product_title", "offers[matched].attributes", "offers[matched].delivered_vnd", "offers[matched].stock"],
    }
