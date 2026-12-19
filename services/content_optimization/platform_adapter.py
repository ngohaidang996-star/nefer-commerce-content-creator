"""Multi-platform content adaptation, bilingual localization (vi-VN / en-US), and campaign planner."""

from __future__ import annotations

from typing import Any

from services.product_data.catalog import format_vnd

SUPPORTED_PLATFORMS = (
    "TikTok",
    "Facebook",
    "Instagram",
    "YouTube",
    "Shopee",
    "Lazada",
    "Website",
    "Email Marketing",
)


def _cta_for_stock(stock: int, brand_tone: str, is_en: bool) -> str:
    if is_en:
        if stock <= 0:
            return "Currently out of stock — follow the store for verified restock updates."
        return "Verify variant attributes and regional shipping cost before confirming."
    if stock <= 0:
        return "Sản phẩm hiện tạm hết hàng — vui lòng theo dõi cập nhật tồn kho mới nhất từ gian hàng."
    if "tối giản" in brand_tone.lower():
        return "Xem chi tiết biến thể và chi phí giao phù hợp với nhu cầu của bạn."
    return "Kiểm tra đúng biến thể và chi phí giao trước khi xác nhận lựa chọn."


def adapt_for_platforms(
    *,
    product_title: str,
    seller: str,
    offer_id: str,
    attributes_text: str,
    item_vnd: int,
    shipping_vnd: int,
    delivered_vnd: int,
    destination: str,
    stock: int,
    audience: str,
    brand_dna: dict[str, Any],
    platforms: list[str] | None = None,
    locale: str = "vi-VN",
) -> list[dict[str, Any]]:
    selected = platforms or ["TikTok", "Facebook", "Instagram", "Shopee"]
    is_en = locale.lower().startswith("en")
    cta = _cta_for_stock(stock, brand_dna.get("tone_of_voice", ""), is_en)
    brand_name = brand_dna.get("name", "Nefer Commerce")

    if is_en:
        price_line = (
            f"Item price {item_vnd:,} VND, shipping to {destination} {shipping_vnd:,} VND "
            f"(total {delivered_vnd:,} VND)."
        )
        stock_badge = f"{stock} units in stock" if stock > 0 else "Out of stock (restock pending)"
    else:
        price_line = (
            f"Giá hàng {format_vnd(item_vnd)}, phí giao đến {destination} {format_vnd(shipping_vnd)} "
            f"(tổng {format_vnd(delivered_vnd)})."
        )
        stock_badge = f"Còn {stock} sản phẩm" if stock > 0 else "Tạm hết hàng (chờ nhập bổ sung)"

    results: list[dict[str, Any]] = []
    for pf in selected:
        if pf == "TikTok":
            copy = (
                (
                    f"[HOOK 3s] Need {product_title} tailored for {audience}? Check verified specs: {attributes_text}!\n"
                    f"• Store & Offer: {seller} ({offer_id})\n"
                    f"• Transparent Total: {price_line}\n"
                    f"• Stock: {stock_badge}\n"
                    f"[CTA] {cta}"
                )
                if is_en
                else (
                    f"[HOOK 3s] Tìm {product_title.lower()} đúng gu {audience.lower()}? Xem ngay {attributes_text}!\n"
                    f"• Điểm chính: {attributes_text} | Gian {seller} ({offer_id})\n"
                    f"• Minh bạch giá: {price_line}\n"
                    f"• Trạng thái: {stock_badge}\n"
                    f"[CTA] {cta}"
                )
            )
            results.append({
                "platform": "TikTok",
                "format": "Short Video Caption + On-Screen Hook",
                "audience_behavior": "Lướt nhanh, cần hook 3 giây đầu và thông số ngắn gọn",
                "copy": copy,
            })
        elif pf == "Facebook":
            copy = (
                (
                    f"[{brand_name}] {product_title} — verified specs for {audience}\n\n"
                    f"Offer {offer_id} (Seller {seller}):\n"
                    f"- Attributes: {attributes_text}\n"
                    f"- Delivery to {destination}: {price_line}\n"
                    f"- Inventory: {stock_badge}\n\n{cta}"
                )
                if is_en
                else (
                    f"[{brand_name}] {product_title} — lựa chọn rõ thông tin cho {audience.lower()}\n\n"
                    f"Thông số xác thực của chào bán {offer_id} (gian {seller}):\n"
                    f"- Chi tiết biến thể: {attributes_text}\n"
                    f"- Chi phí giao đến {destination}: {price_line}\n"
                    f"- Tình trạng kho: {stock_badge}\n\n{cta}"
                )
            )
            results.append({
                "platform": "Facebook",
                "format": "Structured Social Post (Problem-Spec-Price)",
                "audience_behavior": "Đọc kỹ mô tả và so sánh giá giao trước khi nhắn tin hoặc đặt",
                "copy": copy,
            })
        elif pf == "Instagram":
            copy = (
                f"{product_title} | {attributes_text}\n{brand_name} — {price_line} ({stock_badge}).\n{cta}"
                if is_en
                else (
                    f"{product_title} | {attributes_text}\n"
                    f"Gọn gàng cho {audience.lower()} — phong cách {brand_name}.\n"
                    f"{price_line} ({stock_badge}).\n{cta}"
                )
            )
            results.append({
                "platform": "Instagram",
                "format": "Visual Carousel Caption",
                "audience_behavior": "Ưu tiên nhịp chữ ngắn, thẩm mỹ và thông số súc tích cạnh hình ảnh",
                "copy": copy,
            })
        elif pf == "YouTube":
            copy = (
                (
                    f"Product Walkthrough: {product_title} ({offer_id} - {seller})\n"
                    f"00:00 Overview for {audience}\n"
                    f"00:05 Verified attributes: {attributes_text}\n"
                    f"00:10 Regional pricing ({destination}): {price_line}\n"
                    f"Stock status: {stock_badge}. {cta}"
                )
                if is_en
                else (
                    f"Giới thiệu chi tiết {product_title} ({offer_id} - {seller})\n"
                    f"00:00 Tổng quan sản phẩm & đối tượng phù hợp ({audience})\n"
                    f"00:05 Kiểm tra thuộc tính thực tế: {attributes_text}\n"
                    f"00:10 Bảng giá & phí giao đến {destination}: {price_line}\n"
                    f"Trạng thái hiện tại: {stock_badge}. {cta}"
                )
            )
            results.append({
                "platform": "YouTube",
                "format": "Shorts / Video Description + Chapters",
                "audience_behavior": "Cần timestamp rõ ràng và thông tin kiểm chứng ở phần mô tả",
                "copy": copy,
            })
        elif pf in ("Shopee", "Lazada"):
            copy = (
                (
                    f"[{pf.upper()} LISTING - {seller} / {offer_id}]\n"
                    f"Product: {product_title} ({attributes_text})\n"
                    f"Pricing ({destination}): {price_line}\n"
                    f"Inventory: {stock} | {cta}"
                )
                if is_en
                else (
                    f"[{pf.upper()} LISTING - {seller} / {offer_id}]\n"
                    f"Tên sản phẩm: {product_title} ({attributes_text})\n"
                    f"Quy cách & thuộc tính: {attributes_text}\n"
                    f"Giá niêm yết: {format_vnd(item_vnd)} | Phí giao tham chiếu {destination}: {format_vnd(shipping_vnd)} "
                    f"(Tổng {format_vnd(delivered_vnd)})\n"
                    f"Tồn kho hiện có: {stock} | {cta}"
                )
            )
            results.append({
                "platform": pf,
                "format": "Marketplace SKU Bullet Listing",
                "audience_behavior": "So sánh trực tiếp biến thể, giá hàng và phí vận chuyển giữa các gian",
                "copy": copy,
            })
        elif pf == "Website":
            copy = (
                (
                    f"<h1>{product_title}</h1>\n"
                    f"<p><strong>Variant ({offer_id} - {seller}):</strong> {attributes_text}</p>\n"
                    f"<p><strong>Delivery ({destination}):</strong> {price_line}</p>\n"
                    f"<p><strong>Stock:</strong> {stock_badge}. {cta}</p>"
                )
                if is_en
                else (
                    f"<h1>{product_title}</h1>\n"
                    f"<p><strong>Biến thể ({offer_id} - {seller}):</strong> {attributes_text}</p>\n"
                    f"<p><strong>Chi phí giao nhận ({destination}):</strong> {price_line}</p>\n"
                    f"<p><strong>Kho hàng:</strong> {stock_badge}. {cta}</p>"
                )
            )
            results.append({
                "platform": "Website",
                "format": "PDP Structured HTML Snippet",
                "audience_behavior": "Tìm hiểu chi tiết trước khi thêm vào giỏ hàng",
                "copy": copy,
            })
        elif pf == "Email Marketing":
            copy = (
                (
                    f"Subject: Verified details for {product_title} ({offer_id})\n"
                    f"Hello,\nHere is the verified product brief from {brand_name}:\n"
                    f"- Product: {product_title} ({attributes_text})\n"
                    f"- Seller: {seller} | {price_line}\n"
                    f"- Stock: {stock_badge}\n{cta}"
                )
                if is_en
                else (
                    f"Tiêu đề: Thông tin sản phẩm {product_title} ({offer_id}) dành cho bạn\n"
                    f"Chào bạn,\n"
                    f"Dưới đây là hồ sơ sản phẩm đã xác thực từ {brand_name}:\n"
                    f"- Sản phẩm: {product_title} ({attributes_text})\n"
                    f"- Gian bán: {seller} | {price_line}\n"
                    f"- Tồn kho: {stock_badge}\n{cta}"
                )
            )
            results.append({
                "platform": "Email Marketing",
                "format": "Direct CRM Newsletter",
                "audience_behavior": "Đọc thông tin rõ ràng, mạch lạc theo cấu trúc thư",
                "copy": copy,
            })

    for item in results:
        item["localization_note"] = (
            "Localized into en-US preserving source VND figures."
            if is_en
            else f"Bản địa hóa chuẩn tiếng Việt ({locale}), giữ nguyên đơn vị tiền tệ gốc."
        )
    return results


def build_campaign_plan(
    *,
    product_title: str,
    offer_id: str,
    campaign_objective: str,
    brand_dna: dict[str, Any],
    platforms: list[str],
    stock: int,
) -> dict[str, Any]:
    return {
        "campaign_concept": f"{brand_dna.get('name', 'Nefer')} — Minh bạch thông số & giá giao cho {product_title}",
        "objective": campaign_objective or "Chuyển đổi có kiểm chứng & so sánh A/B",
        "key_message": (
            f"{product_title} ({offer_id}) với thuộc tính xác thực, không phóng đại, "
            + ("sẵn sàng giao hàng." if stock > 0 else "đang tạm hết hàng chờ cập nhật tồn.")
        ),
        "content_calendar": [
            {"day": "Ngày 1", "channel": platforms[0] if platforms else "Facebook", "asset": "Listing + Mẫu A (Thuộc tính)"},
            {"day": "Ngày 2", "channel": platforms[1] if len(platforms) > 1 else "TikTok", "asset": "Mẫu B (Tổng giá giao) + Video 15s"},
            {"day": "Ngày 3", "channel": "Tổng hợp A/B", "asset": "Đối chiếu số đơn & tồn kho trước khi tiếp tục"},
        ],
    }
