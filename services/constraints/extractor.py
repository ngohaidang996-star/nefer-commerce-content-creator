"""Constraint Extraction Layer converting natural-language user requests into checkable constraints."""

from __future__ import annotations

import re

from shared.schemas.product_context import UserConstraints


def extract_user_constraints(raw_request: str, locale: str = "vi-VN") -> UserConstraints:
    req = raw_request.strip()
    low = req.lower()

    max_words: int | None = None
    min_words: int | None = None

    m_under = re.search(r"(?:dưới|ít hơn|nhỏ hơn|under|less than|below)\s+(\d+)\s*(?:từ|chữ|words?)\b", low)
    if m_under:
        max_words = max(1, int(m_under.group(1)) - 1)
    else:
        m_max = re.search(r"(?:tối đa|không quá|at most|max)\s+(\d+)\s*(?:từ|chữ|words?)\b", low)
        if m_max:
            max_words = int(m_max.group(1))

    m_min = re.search(r"(?:tối thiểu|ít nhất|trên|at least|min)\s+(\d+)\s*(?:từ|chữ|words?)\b", low)
    if m_min:
        min_words = int(m_min.group(1))

    mention_price = True
    currency_allowed = True
    price_ref_allowed = True
    if re.search(r"(?:không|đừng|tránh|cấm|no|without|do not|don't)\s+(?:nhắc|nêu|đề cập|ghi|kèm|mention|include)(?:\s+đến|\s+tới)?\s+(?:giá|mức giá|giá tiền|tiền|price|pricing)", low):
        mention_price = False
        currency_allowed = False
        price_ref_allowed = False

    mention_promotion = True
    if re.search(r"(?:không|đừng|tránh|cấm|no|without|do not|don't)\s+(?:nhắc|hiển thị|nêu|ghi|mention|show)\s+(?:khuyến mãi|giảm giá|ưu đãi|voucher|promotion|discount)", low):
        mention_promotion = False

    required_keywords: list[str] = []
    for m_kw in re.finditer(r"(?:bắt buộc|phải)\s+(?:có|chứa|gồm)\s+(?:từ khóa|từ|cụm từ)?\s*['\"]([^'\"]+)['\"]", req, flags=re.IGNORECASE):
        required_keywords.append(m_kw.group(1).strip())
    for m_kw_en in re.finditer(r"(?:must include|required keyword)\s*[:=]?\s*['\"]([^'\"]+)['\"]", req, flags=re.IGNORECASE):
        required_keywords.append(m_kw_en.group(1).strip())

    output_language = "en" if (
        locale.lower().startswith("en")
        or any(p in low for p in ("bằng tiếng anh", "in english", "english only", "viết tiếng anh"))
    ) else "vi"

    allow_emoji = not any(p in low for p in ("không dùng emoji", "không emoji", "no emoji", "without emoji"))
    single_sentence = any(p in low for p in ("chỉ trả về một câu", "chỉ một câu", "một câu duy nhất", "đúng một câu", "đúng 1 câu", "chỉ 1 câu", "one sentence", "single sentence"))

    conflicts: list[str] = []
    if max_words is not None and min_words is not None and max_words < min_words:
        conflicts.append(f"Ràng buộc mâu thuẫn: tối đa {max_words} từ nhưng yêu cầu tối thiểu {min_words} từ.")
    if single_sentence and any(p in low for p in ("3 đoạn", "ba đoạn", "nhiều đoạn")):
        conflicts.append("Ràng buộc mâu thuẫn: vừa yêu cầu một câu vừa yêu cầu nhiều đoạn.")
    if not mention_price and any(p in low for p in ("nhấn vào tổng giá", "nêu rõ giá", "kèm giá")):
        conflicts.append("Ràng buộc mâu thuẫn: vừa cấm nhắc giá vừa yêu cầu nêu rõ giá.")

    return UserConstraints(
        raw_request=req,
        max_words=max_words,
        min_words=min_words,
        mention_price=mention_price,
        currency_allowed=currency_allowed,
        price_reference_allowed=price_ref_allowed,
        mention_promotion=mention_promotion,
        required_keywords=required_keywords,
        forbidden_terms=[],
        output_language=output_language,
        allow_emoji=allow_emoji,
        single_sentence=single_sentence,
        output_format="plain_text" if (max_words is not None or single_sentence) else "structured",
        conflicts=conflicts,
    )
