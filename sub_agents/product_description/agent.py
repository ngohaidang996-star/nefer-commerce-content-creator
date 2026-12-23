"""Sub-agent 1: Product Description Agent grounded in unified ProductContext."""

from __future__ import annotations

from typing import Any

from services.product_data.catalog import INDUSTRY_ATTRIBUTE_SPECS, format_vnd
from shared.schemas.product_context import ProductContext, UserConstraints


def format_context_attributes(category: str, attrs: dict[str, Any]) -> tuple[str, list[str]]:
    parts: list[str] = []
    used_keys: list[str] = []

    if category == "Thời trang":
        color = attrs.get("color")
        size = attrs.get("size")
        material = attrs.get("material")
        if material:
            parts.append(f"chất liệu {material.lower()}" if isinstance(material, str) else str(material))
            used_keys.append("material")
        if color:
            parts.append(f"màu {color.lower()}" if isinstance(color, str) else str(color))
            used_keys.append("color")
        if size:
            parts.append(f"cỡ {size}")
            used_keys.append("size")
    elif category == "Gia dụng":
        units = attrs.get("units_per_pack")
        dims = attrs.get("dimensions_cm")
        if units is not None:
            parts.append(f"{units} món mỗi bộ (2 hộp/bộ)" if units == 2 else f"{units} món mỗi bộ")
            used_keys.append("units_per_pack")
        if isinstance(dims, list) and len(dims) == 3:
            parts.append(f"kích thước {dims[0]} x {dims[1]} x {dims[2]} cm")
            used_keys.append("dimensions_cm")
    elif category == "Điện tử":
        for k, prefix in (("model_code", "mã máy "), ("capacity", ""), ("connectivity", "kết nối ")):
            if attrs.get(k):
                parts.append(f"{prefix}{attrs[k]}")
                used_keys.append(k)

    spec = INDUSTRY_ATTRIBUTE_SPECS.get(category, {})
    labels = spec.get("labels", {})
    for k, v in attrs.items():
        if k not in used_keys and v not in (None, "", []):
            label = labels.get(k, k)
            parts.append(f"{label}: {v}")
            used_keys.append(k)

    return ", ".join(parts), used_keys


def run_product_description(
    *,
    case_id: str,
    context: ProductContext,
    constraints: UserConstraints,
    llm_output: dict[str, Any] | None = None,
    offer_index: int = 0,
) -> dict[str, Any]:
    attr_text, used_keys = format_context_attributes(context.category, context.attributes)

    # Use LLM-generated listing directly when provided by NeferAIBrain
    if llm_output and llm_output.get("listing_title") and llm_output.get("listing_description"):
        title = str(llm_output["listing_title"])
        description = str(llm_output["listing_description"])
    else:
        title = context.product_name
        description = f"{context.product_name} ({attr_text})."

    # When fallback didn't include price/shipping/stock and constraints allow full listing
    if llm_output is None and constraints.max_words is None:
        st = context.stock_information
        pr = context.pricing_information
        ship = context.shipping_information
        seller = context.source_metadata.get("seller") or "GH-01"
        offer_id = context.source_metadata.get("offer_id") or context.product_id
        stock_note = (
            f"Tồn kho biến thể {st.selected_variant_id}: {st.selected_variant_available} sản phẩm."
            if st.stock_status == "in_stock"
            else f"Biến thể {st.selected_variant_id or ''} hiện tạm hết hàng (tồn kho = 0)."
        )
        price_note = ""
        if constraints.mention_price and pr.item_vnd is not None:
            if ship.fee_status == "known" and pr.delivered_vnd is not None:
                price_note = (
                    f" Giá hàng {format_vnd(pr.item_vnd)}, phí giao đến {ship.destination} {format_vnd(ship.fee_amount or 0)}, "
                    f"tổng thanh toán {format_vnd(pr.delivered_vnd)}."
                )
            else:
                price_note = f" Giá sản phẩm {format_vnd(pr.item_vnd)}."
        origin = context.verified_claims.get("verified_origin")
        origin_note = f" Xuất xứ xác minh: {origin}." if origin else ""
        description = f"{context.product_name} ({attr_text}) thuộc chào bán {offer_id} của gian {seller}.{price_note} {stock_note}{origin_note}".strip()

    evidence = [
        f"offers[{offer_index}].id={context.source_metadata.get('offer_id')}",
        "product_title",
        "ProductContext.attributes",
        "ProductContext.stock_information",
    ]
    if context.pricing_information.delivered_vnd is not None:
        evidence.append("ProductContext.pricing_information.delivered_vnd")
    if context.verified_claims.get("verified_origin"):
        evidence.append("verified_origin")

    return {
        "sub_agent": "Product Description",
        "case_id": case_id,
        "status": "completed",
        "listing_title": title,
        "listing_description": description,
        "attributes_summary": attr_text,
        "used_attribute_keys": used_keys,
        "evidence": evidence,
        "missing_info": [],
    }
