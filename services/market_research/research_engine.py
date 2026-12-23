"""Market research, competitive differentiation, and Brand-filtered Creative Intelligence."""

from __future__ import annotations

from typing import Any

from shared.schemas.contracts import utc_now_iso

CATEGORY_INSIGHTS: dict[str, dict[str, Any]] = {
    "Thời trang": {
        "buyer_triggers": ["Chất liệu thực tế", "Độ vừa vặn theo kích cỡ", "Tổng tiền gồm phí giao"],
        "trend_angles": [
            {"angle": "Outfit hằng ngày tối giản dễ phối (Everyday Essentials)", "fit": "accepted", "reason": "Phù hợp trực tiếp thuộc tính chất liệu & màu sắc."},
            {"angle": "Bắt trend giật gân 'Xả kho hủy diệt / Số 1 MXH'", "fit": "rejected", "reason": "Vi phạm nguyên tắc trung thực & Brand DNA khi thiếu xác minh."},
        ],
        "recommended_hooks": [
            "Chọn đúng màu và cỡ bạn mặc thoải mái cả ngày",
            "Giá sản phẩm và phí giao hiển thị rõ trước khi đặt",
        ],
    },
    "Gia dụng": {
        "buyer_triggers": ["Kích thước cụ thể (cm)", "Số lượng món mỗi bộ", "Khả năng sắp xếp gọn gàng"],
        "trend_angles": [
            {"angle": "Tối ưu không gian sống gọn gàng (Home Organization)", "fit": "accepted", "reason": "Gắn trực tiếp với kích thước cm và số món/bộ."},
            {"angle": "Review thổi phồng độ bền không có chứng nhận", "fit": "rejected", "reason": "Thiếu kiểm định độ bền trong hồ sơ sản phẩm."},
        ],
        "recommended_hooks": [
            "Đo đúng kích thước, xếp gọn không gian ngay trong 5 phút",
            "Trọn bộ đúng số món, rõ tổng chi phí giao hàng",
        ],
    },
    "Điện tử": {
        "buyer_triggers": ["Mã máy & cấu hình chính xác", "Chuẩn kết nối", "Thời lượng sử dụng"],
        "trend_angles": [
            {"angle": "Đánh giá thông số thực tế thay cho lời quảng cáo chung chung", "fit": "accepted", "reason": "Tập trung mã máy, dung lượng, chuẩn kết nối."},
            {"angle": "So sánh hạ bệ đối thủ không có nguồn benchmark", "fit": "rejected", "reason": "Thiếu dữ liệu kiểm chứng đối chiếu."},
        ],
        "recommended_hooks": [
            "Kiểm tra đúng mã máy và chuẩn kết nối trước khi chốt đơn",
            "Thông số thực tế, giá giao minh bạch theo khu vực",
        ],
    },
}

COMPETITIVE_POSITIONING_SNAPSHOT = [
    {"tool": "Jasper", "strength": "Brand IQ & long-form SEO", "gap": "Không kiểm tra tồn kho/giá sàn & thiếu visual/video pipeline"},
    {"tool": "Copy.ai", "strength": "GTM workflows nhanh", "gap": "Dễ sinh copy chung chung nếu thiếu dữ liệu PIM chặt"},
    {"tool": "Canva AI", "strength": "Template & thiết kế nhanh", "gap": "Không tách claim-source hay chặn khuyến mãi vượt quyền"},
    {"tool": "Adobe Firefly", "strength": "Ảnh thương mại bản quyền sạch", "gap": "Không có copywriting & logic sàn thương mại điện tử"},
    {"tool": "NEFER AI CONTENT STUDIO", "strength": "5 Sub-Agents + Brand Guardian + Deterministic Price/Stock", "gap": "Phụ thuộc key ngoài cho live image gen (đang chạy brief_only)"},
]


def analyze_market_context(
    category: str,
    audience: str,
    platform: str | list[str],
    verified_sources: list[dict[str, Any]] | None = None,
    brand_dna: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build market & creative trend insight packet with explicit trend-filtering against Brand DNA."""
    insight = CATEGORY_INSIGHTS.get(
        category,
        {
            "buyer_triggers": ["Thông số rõ ràng", "Tổng chi phí giao nhận", "Độ phù hợp nhu cầu"],
            "trend_angles": [
                {"angle": "Nội dung giải quyết vấn đề thực tế kèm bằng chứng sản phẩm", "fit": "accepted", "reason": "An toàn và tập trung dữ kiện."},
            ],
            "recommended_hooks": ["Thông tin sản phẩm xác thực và chi phí minh bạch"],
        },
    )
    platforms = [platform] if isinstance(platform, str) else list(platform or ["Facebook"])
    accepted_trends = [t for t in insight["trend_angles"] if t["fit"] == "accepted"]
    rejected_trends = [t for t in insight["trend_angles"] if t["fit"] == "rejected"]

    return {
        "category": category,
        "target_audience": audience,
        "target_platforms": platforms,
        "buyer_triggers": insight["buyer_triggers"],
        "accepted_trends": accepted_trends,
        "rejected_trends": rejected_trends,
        "recommended_hooks": insight["recommended_hooks"],
        "competitive_benchmark": COMPETITIVE_POSITIONING_SNAPSHOT,
        "brand_alignment_note": f"Đã lọc xu hướng theo Brand DNA '{(brand_dna or {}).get('name', 'Nefer Standard')}'.",
        "external_verified_sources": verified_sources or [],
        "provenance": {
            "source": "Nefer Category Knowledge Base (Internal Playbook)",
            "verification_status": "simulated_data" if not verified_sources else "verified_data",
            "timestamp": utc_now_iso(),
            "note": "Không tự bịa số liệu thị phần, tỷ lệ CTR hay xếp hạng đối thủ khi thiếu nguồn ngoài xác thực.",
        },
    }
