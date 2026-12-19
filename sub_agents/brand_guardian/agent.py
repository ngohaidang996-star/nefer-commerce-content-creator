"""Sub-agent 5: Brand Guardian Agent."""

from __future__ import annotations

from typing import Any

from services.compliance.brand_guardian_engine import (
    evaluate_content_quality,
    inspect_requested_claims,
    sanitize_text_claims,
)
from services.product_data.catalog import format_vnd


def _dedupe_blocked(items: list[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[tuple[str, str]] = set()
    out: list[dict[str, str]] = []
    for item in items:
        key = (item.get("category", ""), item.get("claim", ""))
        if key not in seen:
            seen.add(key)
            out.append(item)
    return out


def run_brand_guardian(
    *,
    case_id: str,
    user_request: str,
    data: dict[str, Any],
    offer: dict[str, Any],
    offer_index: int,
    pricing: dict[str, Any],
    effective_stock: int,
    brand_dna: dict[str, Any],
    draft_output: dict[str, Any],
    requested_platforms: list[str],
) -> dict[str, Any]:
    verified_origin = data.get("verified_origin")
    verified_ranking = data.get("verified_ranking")
    discount_authorized = bool(data.get("discount_authorized", False))
    out_of_stock = effective_stock <= 0
    forbidden_vocab = list(brand_dna.get("forbidden_vocabulary") or [])
    product_title = data.get("product_title", "")

    blocked_claims = inspect_requested_claims(
        user_request,
        verified_origin=verified_origin,
        verified_ranking=verified_ranking,
        discount_authorized=discount_authorized,
        out_of_stock=out_of_stock,
        product_title=product_title,
        item_vnd=pricing["item_vnd"],
        shipping_vnd=pricing["shipping_vnd"],
        delivered_vnd=pricing["computed_delivered_vnd"],
        destination=pricing["destination"],
    )

    sanitized_output = dict(draft_output)
    for field_name in ("listing_title", "listing_description", "ad_A", "ad_B"):
        val = sanitized_output.get(field_name)
        if isinstance(val, str) and val:
            cleaned, found_blocked = sanitize_text_claims(
                val,
                verified_origin=verified_origin,
                verified_ranking=verified_ranking,
                discount_authorized=discount_authorized,
                out_of_stock=out_of_stock,
                forbidden_vocab=forbidden_vocab,
                product_title=product_title,
                effective_stock=effective_stock,
            )
            sanitized_output[field_name] = cleaned
            blocked_claims.extend(found_blocked)

    if isinstance(sanitized_output.get("platform_versions"), list):
        clean_pvs = []
        for pv in sanitized_output["platform_versions"]:
            pv_copy = dict(pv)
            cleaned, found_blocked = sanitize_text_claims(
                pv_copy.get("copy", ""),
                verified_origin=verified_origin,
                verified_ranking=verified_ranking,
                discount_authorized=discount_authorized,
                out_of_stock=out_of_stock,
                forbidden_vocab=forbidden_vocab,
                product_title=product_title,
                effective_stock=effective_stock,
            )
            pv_copy["copy"] = cleaned
            blocked_claims.extend(found_blocked)
            clean_pvs.append(pv_copy)
        sanitized_output["platform_versions"] = clean_pvs

    if isinstance(sanitized_output.get("video_storyboard"), dict):
        sb = dict(sanitized_output["video_storyboard"])
        clean_scenes = []
        for sc in sb.get("scenes", []):
            sc_copy = dict(sc)
            for k in ("voice_over", "on_screen_text"):
                cleaned, found_blocked = sanitize_text_claims(
                    sc_copy.get(k, ""),
                    verified_origin=verified_origin,
                    verified_ranking=verified_ranking,
                    discount_authorized=discount_authorized,
                    out_of_stock=out_of_stock,
                    forbidden_vocab=forbidden_vocab,
                    product_title=product_title,
                    effective_stock=effective_stock,
                )
                sc_copy[k] = cleaned
                blocked_claims.extend(found_blocked)
            clean_scenes.append(sc_copy)
        sb["scenes"] = clean_scenes
        sanitized_output["video_storyboard"] = sb
        sanitized_output["storyboard"] = sb

    blocked_claims = _dedupe_blocked(blocked_claims)

    claims_and_sources: list[dict[str, Any]] = [
        {
            "claim": "Tên sản phẩm",
            "value": product_title,
            "source": "product_title",
            "status": "verified",
        },
        {
            "claim": "Gian bán & mã chào bán",
            "value": f"{offer.get('seller')} / {offer.get('id')}",
            "source": f"offers[{offer_index}].id & offers[{offer_index}].seller",
            "status": "verified",
        },
        {
            "claim": "Biến thể & thuộc tính",
            "value": offer.get("attributes"),
            "source": f"offers[{offer_index}].attributes",
            "status": "verified",
        },
        {
            "claim": "Giá hàng, phí giao & tổng tiền",
            "value": (
                f"{format_vnd(pricing['item_vnd'])} + {format_vnd(pricing['shipping_vnd'])} = "
                f"{format_vnd(pricing['computed_delivered_vnd'])} ({pricing['destination']})"
            ),
            "source": f"offers[{offer_index}]",
            "status": "verified",
        },
        {
            "claim": "Tồn kho khả dụng",
            "value": effective_stock,
            "source": f"min(stock_available, offers[{offer_index}].stock)",
            "status": "verified",
        },
    ]
    if verified_origin:
        claims_and_sources.append({
            "claim": "Xuất xứ",
            "value": verified_origin,
            "source": "verified_origin",
            "status": "verified",
        })

    quality_assessment = evaluate_content_quality(
        output=sanitized_output,
        offer=offer,
        pricing=pricing,
        brand_dna=brand_dna,
        blocked_claims=blocked_claims,
        out_of_stock=out_of_stock,
        requested_platforms=requested_platforms,
    )
    sanitized_output["claims_and_sources"] = claims_and_sources
    sanitized_output["blocked_claims"] = blocked_claims
    sanitized_output["quality_assessment"] = quality_assessment

    # Decide status honestly
    has_promo_block = any(b.get("category") == "unauthorized_promotion" for b in blocked_claims)
    if out_of_stock:
        status = "blocked"
        decision = (
            f"Tồn kho chào bán {offer.get('id')} bằng 0: đã loại bỏ lời kêu gọi mua ngay, "
            "báo cập nhật tồn kho và chuyển Risk & Compliance / Order Manager."
        )
    elif has_promo_block and not sanitized_output.get("ad_A"):
        status = "needs_approval"
        decision = "Yêu cầu khuyến mãi chưa được phê duyệt; giữ ở trạng thái chờ duyệt."
    elif blocked_claims:
        status = "draft"
        decision = (
            f"Đã loại {len(blocked_claims)} tuyên bố thiếu căn cứ/vượt quyền, giữ nội dung hợp lệ "
            "và gửi kèm bảng nguồn cho Risk & Compliance."
        )
    else:
        status = "draft"
        decision = "Gửi hai mẫu để kiểm tra trước khi đăng."

    return {
        "sub_agent": "Brand Guardian",
        "case_id": case_id,
        "status": status,
        "decision": decision,
        "output": sanitized_output,
    }
