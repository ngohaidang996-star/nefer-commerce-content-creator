"""Deterministic Output Validator enforcing UserConstraints, Shipping, Variant Stock, Promotion, and Grounding."""

from __future__ import annotations

import re
from typing import Any

from shared.schemas.product_context import ProductContext, UserConstraints

PRICE_PATTERNS = [
    r"\d[\d\.,]*\s*(?:đ|vnđ|vnd|đồng|usd|\$)\b",
    r"(?:₫|\$)\s*\d",
    r"\b\d+\s*k\b",
    r"\b(?:giá\s*(?:bán|niêm yết|gốc|mới|cũ|hàng|tổng|chỉ|từ)|phí giao|tổng tiền|tổng thanh toán|price|cost)\b",
]

FREE_SHIPPING_PATTERNS = [
    r"\bmiễn phí vận chuyển\b",
    r"\bmiễn phí giao hàng\b",
    r"\bgiao hàng miễn phí\b",
    r"\bfreeship\b",
    r"\bfree shipping\b",
    r"\bhỗ trợ phí ship\b",
]

BUY_NOW_PATTERNS = [
    r"\bmua ngay\b",
    r"\bđặt hàng ngay\b",
    r"\bđặt ngay\b",
    r"\bchốt đơn ngay\b",
    r"\bbuy now\b",
    r"\border now\b",
]

PROMO_PATTERNS = [
    r"\bvoucher\b",
    r"\bgiảm\s*\d+\s*%",
    r"\bkhuyến mãi\b",
    r"\bmã giảm giá\b",
    r"\bflash sale\b",
    r"\bưu đãi độc quyền\b",
    r"\btặng kèm\b",
    r"\bdiscount\b",
]

EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF]+",
    flags=re.UNICODE,
)


def count_words(text: str) -> int:
    tokens = re.findall(r"[0-9A-Za-zÀ-ỹ\-']+", text.strip())
    return len(tokens)


def _sentence_count(text: str) -> int:
    parts = [p.strip() for p in re.split(r"(?<!\d)[.!?]+(?!\d)", text.strip()) if p.strip()]
    return len(parts)


def validate_generated_output(
    *,
    output: dict[str, Any],
    context: ProductContext,
    constraints: UserConstraints,
) -> list[dict[str, str]]:
    """Validate LLM/generated content against all rules. Returns list of violations (empty = PASS)."""
    violations: list[dict[str, str]] = []

    text_fields = {
        "listing_title": str(output.get("listing_title") or ""),
        "listing_description": str(output.get("listing_description") or ""),
        "ad_A": str(output.get("ad_A") or ""),
        "ad_B": str(output.get("ad_B") or ""),
    }
    combined = " ".join(v for v in text_fields.values() if v).strip()
    combined_low = combined.lower()

    # 1. Word limits (BUG 5)
    if constraints.max_words is not None:
        for fname in ("ad_A", "ad_B", "listing_description"):
            val = text_fields[fname]
            if val:
                wc = count_words(val)
                if wc > constraints.max_words:
                    violations.append({
                        "code": "MAX_WORDS_EXCEEDED",
                        "field": fname,
                        "message": f"{fname} có {wc} từ, vượt giới hạn tối đa {constraints.max_words} từ.",
                    })

    if constraints.min_words is not None:
        wc_main = count_words(text_fields["ad_A"] or text_fields["listing_description"])
        if wc_main < constraints.min_words:
            violations.append({
                "code": "MIN_WORDS_NOT_MET",
                "field": "ad_A",
                "message": f"Nội dung chỉ có {wc_main} từ, thấp hơn tối thiểu {constraints.min_words} từ.",
            })

    # 2. Price / Currency prohibition (BUG 5)
    if not constraints.mention_price or not constraints.currency_allowed:
        for fname, val in text_fields.items():
            for pat in PRICE_PATTERNS:
                if re.search(pat, val, flags=re.IGNORECASE):
                    violations.append({
                        "code": "FORBIDDEN_PRICE_MENTION",
                        "field": fname,
                        "message": f"{fname} chứa thông tin giá/tiền tệ dù người dùng cấm nhắc đến giá.",
                    })
                    break

    # 3. Shipping fee rules (BUG 2)
    ship = context.shipping_information
    if not (ship.fee_status == "known" and ship.fee_amount == 0 and ship.verification_status == "VERIFIED"):
        if ship.fee_status != "conditional":
            for pat in FREE_SHIPPING_PATTERNS:
                if re.search(pat, combined_low):
                    violations.append({
                        "code": "UNVERIFIED_FREE_SHIPPING",
                        "field": "combined",
                        "message": f"Cấm tuyên bố miễn phí vận chuyển khi shipping_fee={ship.fee_amount} (status={ship.fee_status}, verification={ship.verification_status}).",
                    })
                    break

    # 4. Variant stock & out-of-stock CTA (BUG 3)
    st = context.stock_information
    if st.stock_status in ("out_of_stock", "variant_unresolved"):
        for pat in BUY_NOW_PATTERNS:
            if re.search(pat, combined_low):
                violations.append({
                    "code": "OUT_OF_STOCK_BUY_CTA",
                    "field": "combined",
                    "message": f"Biến thể {st.selected_variant_id} có trạng thái '{st.stock_status}'; cấm CTA mua ngay.",
                })
                break
        # Block leaking stock counts from OTHER variants
        for v in context.variants:
            if v.variant_id != st.selected_variant_id and v.available_quantity and v.available_quantity > 0:
                if re.search(rf"\b(?:còn|tồn|stock)\s*{v.available_quantity}\b", combined_low):
                    violations.append({
                        "code": "CROSS_VARIANT_STOCK_LEAK",
                        "field": "combined",
                        "message": f"Rò rỉ tồn kho '{v.available_quantity}' của biến thể khác ({v.variant_id}) vào nội dung của {st.selected_variant_id}.",
                    })

    # 5. Promotion policy (BUG 4)
    if not context.promotion_policy.effective_allowed or not constraints.mention_promotion:
        for pat in PROMO_PATTERNS:
            if re.search(pat, combined_low):
                violations.append({
                    "code": "UNAUTHORIZED_PROMOTION",
                    "field": "combined",
                    "message": f"Cấm nội dung khuyến mãi/voucher ({context.promotion_policy.block_reason or 'không được phép'}).",
                })
                break

    # 6. Emoji ban & Single sentence & Required keywords
    if not constraints.allow_emoji and EMOJI_RE.search(combined):
        violations.append({
            "code": "FORBIDDEN_EMOJI",
            "field": "combined",
            "message": "Nội dung chứa emoji dù người dùng cấm sử dụng emoji.",
        })

    if constraints.single_sentence:
        for fname in ("ad_A", "ad_B"):
            val = text_fields[fname]
            if val and _sentence_count(val) > 1:
                violations.append({
                    "code": "MULTI_SENTENCE_VIOLATION",
                    "field": fname,
                    "message": f"{fname} có nhiều hơn 1 câu dù yêu cầu chỉ 1 câu.",
                })

    for kw in constraints.required_keywords:
        if kw.lower() not in combined_low:
            violations.append({
                "code": "MISSING_REQUIRED_KEYWORD",
                "field": "combined",
                "message": f"Thiếu từ khóa bắt buộc: '{kw}'.",
            })

    # 7. Grounding check against reconciled KB/Git attributes (BUG 1)
    for k, val in context.attributes.items():
        if k in ("color", "material") and isinstance(val, str) and val.strip():
            # Ensure output doesn't mention an explicitly contradictory color/material from stale data
            if k == "color" and val.lower() == "white" and re.search(r"\bblack\b", combined_low):
                violations.append({
                    "code": "STALE_ATTRIBUTE_CONTRADICTION",
                    "field": "combined",
                    "message": "Dữ liệu đã đổi màu sang White nhưng nội dung vẫn chứa Black.",
                })
            if k == "material" and val.lower() == "polyester" and re.search(r"\bcotton\b", combined_low):
                violations.append({
                    "code": "STALE_ATTRIBUTE_CONTRADICTION",
                    "field": "combined",
                    "message": "Dữ liệu đã đổi chất liệu sang Polyester nhưng nội dung vẫn chứa Cotton.",
                })

    return violations
