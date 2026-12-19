"""Market & content trend research engine with explicit provenance separation."""

from __future__ import annotations

from typing import Any

from shared.schemas.contracts import utc_now_iso

CATEGORY_INSIGHTS: dict[str, dict[str, Any]] = {
    "Thời trang": {
        "buyer_triggers": ["Chất liệu thực tế", "Độ vừa vặn theo kích cỡ", "Tổng tiền gồm phí giao"],
        "trend_angles": [
            "Outfit hằng ngày tối giản dễ phối (everyday essentials)",
            "Minh bạch chất liệu & hướng dẫn chọn size giúp giảm tỷ lệ đổi trả",
        ],
        "recommended_hooks": [
            "Chọn đúng màu và cỡ bạn mặc thoải mái cả ngày",
            "Giá sản phẩm và phí giao hiển thị rõ trước khi đặt",
        ],
    },
    "Gia dụng": {
        "buyer_triggers": ["Kích thước cụ thể (cm)", "Số lượng món mỗi bộ", "Khả năng sắp xếp gọn gàng"],
        "trend_angles": [
            "Sắp xếp không gian sống gọn gàng (home organization)",
            "So sánh giá trọn bộ minh bạch theo số món",
        ],
        "recommended_hooks": [
            "Đo đúng kích thước, xếp gọn không gian ngay trong 5 phút",
            "Trọn bộ đúng số món, rõ tổng chi phí giao hàng",
        ],
    },
    "Điện tử": {
        "buyer_triggers": ["Mã máy & cấu hình chính xác", "Chuẩn kết nối", "Thời lượng sử dụng"],
        "trend_angles": [
            "Đánh giá thông số thực tế thay cho lời quảng cáo chung chung",
            "Tương thích thiết bị làm việc và học tập từ xa",
        ],
        "recommended_hooks": [
            "Kiểm tra đúng mã máy và chuẩn kết nối trước khi chốt đơn",
            "Thông số thực tế, giá giao minh bạch theo khu vực",
        ],
    },
}


def analyze_market_context(
    category: str,
    audience: str,
    platform: str | list[str],
    verified_sources: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build market & content insight packet without inventing external market metrics."""
    insight = CATEGORY_INSIGHTS.get(
        category,
        {
            "buyer_triggers": ["Thông số rõ ràng", "Tổng chi phí giao nhận", "Độ phù hợp nhu cầu"],
            "trend_angles": ["Nội dung giải quyết vấn đề thực tế kèm bằng chứng sản phẩm"],
            "recommended_hooks": ["Thông tin sản phẩm xác thực và chi phí minh bạch"],
        },
    )
    platforms = [platform] if isinstance(platform, str) else list(platform or ["Facebook"])
    return {
        "category": category,
        "target_audience": audience,
        "target_platforms": platforms,
        "buyer_triggers": insight["buyer_triggers"],
        "content_trend_angles": insight["trend_angles"],
        "recommended_hooks": insight["recommended_hooks"],
        "external_verified_sources": verified_sources or [],
        "provenance": {
            "source": "Nefer Category Knowledge Base (Internal Playbook)",
            "verification_status": "simulated_data" if not verified_sources else "verified_data",
            "timestamp": utc_now_iso(),
            "note": "Không tự bịa số liệu thị phần, tỷ lệ CTR hay xếp hạng đối thủ khi thiếu nguồn ngoài xác thực.",
        },
    }
