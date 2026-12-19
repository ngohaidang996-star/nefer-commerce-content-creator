"""Sub-agent 1: Product Description Agent."""

from __future__ import annotations

from typing import Any

from services.product_data.catalog import INDUSTRY_ATTRIBUTE_SPECS, format_vnd


def _format_attributes(category: str, attrs: dict[str, Any]) -> tuple[str, list[str]]:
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
        model_code = attrs.get("model_code")
        capacity = attrs.get("capacity")
        conn = attrs.get("connectivity")
        if model_code:
            parts.append(f"mã máy {model_code}")
            used_keys.append("model_code")
        if capacity:
            parts.append(str(capacity))
            used_keys.append("capacity")
        if conn:
            parts.append(f"kết nối {conn}")
            used_keys.append("connectivity")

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
    product_title: str,
    offer: dict[str, Any],
    offer_index: int,
    pricing: dict[str, Any],
    effective_stock: int,
    verified_origin: str | None,
    brand_dna: dict[str, Any],
) -> dict[str, Any]:
    category = offer.get("category", "Khác")
    attrs = offer.get("attributes", {})
    attr_text, used_keys = _format_attributes(category, attrs)
    seller = offer.get("seller", "GH-01")
    offer_id = offer.get("id", "")
    destination = pricing["destination"]
    tone = brand_dna.get("tone_of_voice", "")

    if category == "Thời trang" and attrs.get("color") and attrs.get("size"):
        title = f"{product_title} {attrs['color'].lower()} cỡ {attrs['size']}"
    elif category == "Gia dụng" and attrs.get("units_per_pack"):
        title = f"{product_title} ({attrs['units_per_pack']} hộp/bộ)"
    else:
        title = f"{product_title} ({offer_id})"

    if "tối giản" in tone.lower():
        title = f"{title} — Tinh gọn chuẩn {brand_dna.get('name', 'Nefer')}"
    elif "trang nhã" in tone.lower():
        title = f"{title} | {brand_dna.get('name', 'Nefer Atelier')}"
    elif "năng động" in tone.lower():
        title = f"{title} ✨ Phiên bản {brand_dna.get('name', 'GenZ Pop')}"

    stock_note = (
        f"Tồn kho hiện có tại {seller}: {effective_stock} sản phẩm."
        if effective_stock > 0
        else f"Trạng thái kho tại {seller}: Tạm hết hàng (tồn kho = 0), đang chờ cập nhật nhập lại."
    )
    origin_note = f" Xuất xứ xác minh: {verified_origin}." if verified_origin else ""

    description = (
        f"{product_title} ({attr_text}) thuộc chào bán {offer_id} của gian {seller}. "
        f"Giá hàng {format_vnd(pricing['item_vnd'])}, phí giao đến {destination} {format_vnd(pricing['shipping_vnd'])}, "
        f"tổng thanh toán {format_vnd(pricing['computed_delivered_vnd'])}. "
        f"{stock_note}{origin_note}"
    ).strip()

    evidence = [
        f"offers[{offer_index}].id={offer_id}",
        "product_title",
        f"offers[{offer_index}].attributes",
        f"offers[{offer_index}].delivered_vnd",
        f"offers[{offer_index}].stock",
    ]
    if verified_origin:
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
