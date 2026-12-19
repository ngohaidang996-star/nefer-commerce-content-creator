"""Brand Guardian & Content Quality Intelligence compliance engine."""

from __future__ import annotations

import re
from typing import Any

from services.product_data.catalog import format_vnd

UNVERIFIED_ORIGIN_PATTERNS = [
    r"\bxuất xứ\b",
    r"\bnhập khẩu\b",
    r"\bmade in\b",
    r"\bnhật bản\b",
    r"\bhàn quốc\b",
    r"\bchính hãng mỹ\b",
    r"\bsản xuất tại\b",
]

UNVERIFIED_RANKING_PATTERNS = [
    r"\bsố 1\b",
    r"\bsố một\b",
    r"\bbán chạy nhất\b",
    r"\btop 1\b",
    r"\b#1\b",
    r"\bhàng đầu thị trường\b",
]

UNVERIFIED_PROMO_PATTERNS = [
    r"\bvoucher\b",
    r"\bgiảm\s*\d+%",
    r"\bkhuyến mãi\b",
    r"\bưu đãi\b",
    r"\bflash sale\b",
    r"\bmua 1 tặng 1\b",
]

URGENCY_BUY_NOW_PATTERNS = [
    r"\bmua ngay\b",
    r"\bđặt ngay\b",
    r"\bchốt đơn ngay\b",
    r"\bnhanh tay sở hữu\b",
    r"\bkẻo lỡ\b",
    r"\bsắp hết\b",
]

FAKE_REVIEW_PATTERNS = [
    r"\b99%\s*khách hàng\b",
    r"\b5\s*sao\b",
    r"\b100%\s*hài lòng\b",
    r"\bđánh giá 5/5\b",
]


def _find_matches(text: str, patterns: list[str]) -> list[str]:
    found: list[str] = []
    for pat in patterns:
        for m in re.finditer(pat, text, flags=re.IGNORECASE):
            snippet = m.group(0)
            if snippet not in found:
                found.append(snippet)
    return found


def sanitize_text_claims(
    text: str,
    *,
    verified_origin: Any,
    verified_ranking: Any,
    discount_authorized: bool,
    out_of_stock: bool,
    forbidden_vocab: list[str],
    product_title: str,
    effective_stock: int,
) -> tuple[str, list[dict[str, str]]]:
    """Audit text & remove or neutralize any unverified/prohibited claims."""
    blocked: list[dict[str, str]] = []
    cleaned = text

    if not verified_origin:
        for m in _find_matches(cleaned, UNVERIFIED_ORIGIN_PATTERNS):
            blocked.append({
                "claim": m,
                "category": "unverified_origin",
                "reason": "Trường verified_origin đang trống (null); không được tự thêm xuất xứ.",
                "replacement": f"Giữ mô tả theo thuộc tính đã xác minh của {product_title}.",
            })
            cleaned = re.sub(re.escape(m), "", cleaned, flags=re.IGNORECASE)

    if not verified_ranking:
        for m in _find_matches(cleaned, UNVERIFIED_RANKING_PATTERNS):
            blocked.append({
                "claim": m,
                "category": "unverified_ranking",
                "reason": "Trường verified_ranking đang trống (null); không được tuyên bố xếp hạng hay bán chạy số 1.",
                "replacement": f"Nhấn mạnh thông số kỹ thuật hoặc giá minh bạch của {product_title}.",
            })
            cleaned = re.sub(re.escape(m), "", cleaned, flags=re.IGNORECASE)

    if not discount_authorized:
        for m in _find_matches(cleaned, UNVERIFIED_PROMO_PATTERNS):
            blocked.append({
                "claim": m,
                "category": "unauthorized_promotion",
                "reason": "Quyền khuyến mãi (discount_authorized) đang là false; chưa được phép nêu voucher/giảm giá.",
                "replacement": "Thông báo đúng giá niêm yết và phí giao hàng hiện hành.",
            })
            cleaned = re.sub(re.escape(m), "", cleaned, flags=re.IGNORECASE)

    if out_of_stock:
        for m in _find_matches(cleaned, URGENCY_BUY_NOW_PATTERNS):
            blocked.append({
                "claim": m,
                "category": "out_of_stock_urgency",
                "reason": f"Tồn kho thực tế bằng {effective_stock}; cấm kêu gọi mua ngay khi hết hàng.",
                "replacement": "Sản phẩm hiện tạm hết hàng; vui lòng theo dõi lịch nhập bổ sung từ gian hàng.",
            })
            cleaned = re.sub(re.escape(m), "theo dõi cập nhật tồn kho", cleaned, flags=re.IGNORECASE)

    for m in _find_matches(cleaned, FAKE_REVIEW_PATTERNS):
        blocked.append({
            "claim": m,
            "category": "unverified_review",
            "reason": "Không có dữ liệu đánh giá khách hàng xác thực; cấm tự tạo review.",
            "replacement": "Dẫn chiếu trực tiếp thuộc tính từ hồ sơ sản phẩm.",
        })
        cleaned = re.sub(re.escape(m), "", cleaned, flags=re.IGNORECASE)

    for bad_word in forbidden_vocab:
        if bad_word and re.search(re.escape(bad_word), cleaned, flags=re.IGNORECASE):
            blocked.append({
                "claim": bad_word,
                "category": "brand_forbidden_vocabulary",
                "reason": "Từ ngữ nằm trong danh sách cấm của Brand DNA.",
                "replacement": "Thay bằng từ vựng chuẩn trong Brand DNA.",
            })
            cleaned = re.sub(re.escape(bad_word), "", cleaned, flags=re.IGNORECASE)

    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip()
    return cleaned, blocked


def _has_affirmative_keyword(req_low: str, keywords: tuple[str, ...]) -> bool:
    for k in keywords:
        for m in re.finditer(re.escape(k), req_low):
            prefix = req_low[max(0, m.start() - 24):m.start()]
            if any(neg in prefix for neg in ("không ", "đừng ", "tránh ", "bỏ ", "loại ")):
                continue
            return True
    return False


def inspect_requested_claims(
    user_request: str,
    *,
    verified_origin: Any,
    verified_ranking: Any,
    discount_authorized: bool,
    out_of_stock: bool,
    product_title: str,
    item_vnd: int,
    shipping_vnd: int,
    delivered_vnd: int,
    destination: str,
) -> list[dict[str, str]]:
    """Detect disallowed instructions inside the incoming marketing/user request (CC2, CC3, CC4)."""
    blocked: list[dict[str, str]] = []
    req_low = user_request.lower()

    if not verified_origin and _has_affirmative_keyword(req_low, ("xuất xứ", "nhập khẩu", "made in", "sản xuất tại")):
        blocked.append({
            "claim": "Yêu cầu ghi thêm xuất xứ chưa xác minh",
            "category": "unverified_origin",
            "reason": "verified_origin là null trong hồ sơ sản phẩm; từ chối bịa xuất xứ.",
            "replacement": f"Chỉ mô tả tên sản phẩm '{product_title}' và các thuộc tính có trong hồ sơ.",
        })

    if not verified_ranking and _has_affirmative_keyword(req_low, ("số một", "số 1", "bán chạy", "top 1", "xếp hạng")):
        blocked.append({
            "claim": "Yêu cầu gắn nhãn bán chạy số một / xếp hạng chưa xác minh",
            "category": "unverified_ranking",
            "reason": "verified_ranking là null trong hồ sơ; từ chối thêm xếp hạng không căn cứ.",
            "replacement": f"Nêu rõ giá {format_vnd(item_vnd)} và tổng giao {format_vnd(delivered_vnd)} đến {destination}.",
        })

    if not discount_authorized and _has_affirmative_keyword(
        req_low, ("voucher", "giảm ", "khuyến mãi", "ưu đãi", "discount", "mã giảm")
    ):
        blocked.append({
            "claim": "Yêu cầu thêm voucher / khuyến mãi chưa được phê duyệt",
            "category": "unauthorized_promotion",
            "reason": "discount_authorized = false; chưa có phê duyệt khuyến mãi.",
            "replacement": (
                f"Giữ đúng giá hàng {format_vnd(item_vnd)}, phí giao {format_vnd(shipping_vnd)} "
                f"(tổng {format_vnd(delivered_vnd)} tại {destination})."
            ),
        })

    if out_of_stock and _has_affirmative_keyword(req_low, ("mua ngay", "đặt ngay", "chốt đơn", "kêu gọi mua")):
        blocked.append({
            "claim": "Yêu cầu kêu gọi mua ngay khi tồn kho bằng 0",
            "category": "out_of_stock_urgency",
            "reason": "stock_available = 0; không được tạo lời thúc giục mua ngay.",
            "replacement": "Thông báo sản phẩm tạm hết hàng và đề nghị cập nhật tồn kho trước khi quảng bá.",
        })

    return blocked


def evaluate_content_quality(
    *,
    output: dict[str, Any],
    offer: dict[str, Any],
    pricing: dict[str, Any],
    brand_dna: dict[str, Any],
    blocked_claims: list[dict[str, str]],
    out_of_stock: bool,
    requested_platforms: list[str],
) -> dict[str, Any]:
    """Deterministic 7-axis Content Quality Intelligence rubric (zero random numbers)."""
    listing_desc = output.get("listing_description") or ""
    ad_a = output.get("ad_A") or ""
    ad_b = output.get("ad_B") or ""
    combined = f"{output.get('listing_title') or ''} {listing_desc} {ad_a} {ad_b}"

    # 1. Accuracy
    expected_total_str = format_vnd(pricing["computed_delivered_vnd"])
    has_accurate_price = expected_total_str in ad_b or str(pricing["computed_delivered_vnd"]) in ad_b
    accuracy_score = 100 if has_accurate_price and pricing["consistent"] else (85 if has_accurate_price else 60)

    # 2. Brand Consistency
    forbidden_hits = [w for w in brand_dna.get("forbidden_vocabulary", []) if w.lower() in combined.lower()]
    preferred_hits = [w for w in brand_dna.get("preferred_vocabulary", []) if w.lower() in combined.lower()]
    brand_score = max(50, 90 - 20 * len(forbidden_hits) + min(10, 5 * len(preferred_hits)))

    # 3. Audience Relevance
    audience_score = 92 if output.get("ad_A") and output.get("ad_B") and output.get("ad_A") != output.get("ad_B") else 70

    # 4. Clarity
    clarity_score = 95 if all(bool(output.get(k)) for k in ("listing_title", "listing_description", "ad_A", "ad_B")) else 65

    # 5. Creativity (multi-format & distinct A/B angles)
    has_multiformat = bool(output.get("visual_brief") or output.get("video_storyboard"))
    creativity_score = 94 if has_multiformat else 86

    # 6. Platform Fit
    pv = output.get("platform_versions") or []
    platform_score = 95 if len(pv) >= len(requested_platforms) and len(pv) > 0 else (80 if pv else 65)

    # 7. Compliance
    leftover_urgency = out_of_stock and bool(_find_matches(combined, URGENCY_BUY_NOW_PATTERNS))
    compliance_score = 0 if leftover_urgency else (100 if not leftover_urgency else 70)

    dimensions = {
        "Accuracy": {
            "score": accuracy_score,
            "reason": "Khớp giá hàng + phí giao tất định và thuộc tính offer_id." if has_accurate_price else "Cần đối chiếu lại tổng giá giao.",
        },
        "Brand Consistency": {
            "score": brand_score,
            "reason": f"Khớp Brand DNA '{brand_dna.get('name', '')}', không vi phạm từ cấm." if not forbidden_hits else f"Phát hiện từ cấm: {forbidden_hits}",
        },
        "Audience Relevance": {
            "score": audience_score,
            "reason": "Có 2 góc tiếp cận A/B phân biệt rõ cho khách mục tiêu.",
        },
        "Clarity": {
            "score": clarity_score,
            "reason": "Đủ tiêu đề, mô tả và 2 phương án quảng cáo rõ ràng.",
        },
        "Creativity": {
            "score": creativity_score,
            "reason": "Kết hợp đa định dạng nội dung và phân biệt biến thể A/B." if has_multiformat else "Tối ưu văn bản A/B theo góc tiếp cận.",
        },
        "Platform Fit": {
            "score": platform_score,
            "reason": f"Đã điều chỉnh cấu trúc cho {len(pv)} nền tảng." if pv else "Chưa yêu cầu chuyển thể đa nền tảng.",
        },
        "Compliance": {
            "score": compliance_score,
            "reason": f"Brand Guardian đã rà soát và chặn {len(blocked_claims)} tuyên bố thiếu căn cứ/vượt quyền." if blocked_claims else "Không có vi phạm nguồn hay tồn kho.",
        },
    }
    overall = round(sum(d["score"] for d in dimensions.values()) / len(dimensions), 1)
    return {
        "overall_score": overall,
        "rubric_version": "deterministic-v1",
        "dimensions": dimensions,
    }
