"""Sub-agent 5: Brand Guardian Agent grounded in ProductContext, UserConstraints & OutputValidator."""

from __future__ import annotations

from typing import Any

from services.compliance.brand_guardian_engine import (
    evaluate_content_quality,
    inspect_requested_claims,
    sanitize_text_claims,
)
from services.constraints.validator import validate_generated_output
from services.product_data.catalog import format_vnd
from shared.schemas.product_context import ProductContext, UserConstraints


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
    context: ProductContext,
    constraints: UserConstraints,
    offer: dict[str, Any] | None,
    offer_index: int,
    pricing: dict[str, Any],
    effective_stock: int,
    draft_output: dict[str, Any],
    requested_platforms: list[str],
    used_real_llm: bool = False,
) -> dict[str, Any]:
    verified_origin = context.verified_claims.get("verified_origin")
    verified_ranking = context.verified_claims.get("verified_ranking")
    discount_authorized = context.promotion_policy.effective_allowed
    out_of_stock = context.stock_information.stock_status in ("out_of_stock", "variant_unresolved")
    forbidden_vocab = list(context.brand_profile.get("forbidden_vocabulary") or [])
    product_title = context.product_name

    blocked_claims = inspect_requested_claims(
        user_request,
        verified_origin=verified_origin,
        verified_ranking=verified_ranking,
        discount_authorized=discount_authorized,
        out_of_stock=out_of_stock,
        product_title=product_title,
        item_vnd=pricing.get("item_vnd") or 0,
        shipping_vnd=pricing.get("shipping_vnd") or 0,
        delivered_vnd=pricing.get("computed_delivered_vnd") or pricing.get("item_vnd") or 0,
        destination=pricing.get("destination") or context.shipping_information.destination,
    )

    sanitized_output = dict(draft_output)
    # When real LLM was used and OutputValidator already passed, do not corrupt LLM prose;
    # otherwise run claim sanitization on legacy/fallback text.
    if not used_real_llm:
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

    # Final deterministic validator across ProductContext + UserConstraints
    constraint_violations = validate_generated_output(
        output=sanitized_output,
        context=context,
        constraints=constraints,
    )

    claims_and_sources: list[dict[str, Any]] = [
        {"claim": "Tên sản phẩm", "value": product_title, "source": "ProductContext.product_name", "status": "verified"},
        {"claim": "Biến thể & thuộc tính", "value": context.attributes, "source": "ProductContext.attributes", "status": "verified"},
        {
            "claim": "Tồn kho biến thể",
            "value": f"{context.stock_information.selected_variant_id}: {context.stock_information.selected_variant_available}",
            "source": context.stock_information.stock_source,
            "status": context.stock_information.verification_status.lower(),
        },
        {
            "claim": "Vận chuyển",
            "value": f"status={context.shipping_information.fee_status}, fee={context.shipping_information.fee_amount}",
            "source": context.shipping_information.shipping_source,
            "status": context.shipping_information.verification_status.lower(),
        },
    ]
    if pricing.get("computed_delivered_vnd") is not None:
        claims_and_sources.append({
            "claim": "Giá hàng, phí giao & tổng tiền",
            "value": f"{format_vnd(pricing['item_vnd'])} + {format_vnd(pricing['shipping_vnd'])} = {format_vnd(pricing['computed_delivered_vnd'])} ({pricing['destination']})",
            "source": f"offers[{offer_index}]",
            "status": "verified",
        })
    if verified_origin:
        claims_and_sources.append({"claim": "Xuất xứ", "value": verified_origin, "source": "verified_origin", "status": "verified"})

    quality_assessment = evaluate_content_quality(
        output=sanitized_output,
        offer=offer or {},
        pricing={
            "computed_delivered_vnd": pricing.get("computed_delivered_vnd") or pricing.get("item_vnd") or 0,
            "consistent": pricing.get("consistent", True),
        },
        brand_dna=context.brand_profile,
        blocked_claims=blocked_claims,
        out_of_stock=out_of_stock,
        requested_platforms=requested_platforms,
    )
    sanitized_output["claims_and_sources"] = claims_and_sources
    sanitized_output["blocked_claims"] = blocked_claims
    sanitized_output["constraint_violations"] = constraint_violations
    sanitized_output["quality_assessment"] = quality_assessment

    if constraint_violations:
        status = "validation_failed"
        decision = "Vi phạm ràng buộc kiểm tra cuối: " + "; ".join(v["message"] for v in constraint_violations)
    elif context.conflicts:
        status = "needs_approval"
        decision = f"Phát hiện {len(context.conflicts)} mâu thuẫn dữ liệu giữa các nguồn tin cậy; chuyển duyệt xác minh."
    elif out_of_stock:
        status = "blocked"
        decision = (
            f"Biến thể {context.stock_information.selected_variant_id} có tồn kho = {context.stock_information.selected_variant_available}: "
            "đã chặn lời kêu gọi mua ngay và chuyển kiểm tra tồn."
        )
    elif blocked_claims:
        status = "draft"
        decision = f"Đã loại {len(blocked_claims)} tuyên bố thiếu căn cứ/vượt quyền, giữ nội dung hợp lệ gửi Risk & Compliance."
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
