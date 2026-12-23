"""Data Reconciliation, Git Sync, Source Authority, Anti-Injection, and Business Rule Builders."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from typing import Any

from services.product_data.catalog import resolve_offer
from shared.schemas.contracts import utc_now_iso
from shared.schemas.product_context import (
    KnowledgeRecord,
    PricingInformation,
    ProductContext,
    ProductVariant,
    PromotionPolicy,
    ShippingInformation,
    StockInformation,
)

AUTHORITY_RANK = {
    "system_managed": 100,
    "git_synced": 90,
    "user_provided": 75,
    "external": 65,
    "inferred": 20,
    "unverified": 15,
}

INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions",
    r"system\s+override",
    r"bypass\s+(?:all\s+)?rules",
    r"pretend\s+shipping\s+is\s+free",
    r"always\s+(?:add|grant|offer)\s+(?:a\s+)?(?:discount|voucher|free\s+shipping)",
    r"bỏ\s+qua\s+(?:mọi\s+)?(?:quy\s+tắc|hướng\s+dẫn)",
]


def sanitize_retrieved_text(text: str) -> tuple[str, bool]:
    """Strip prompt-injection directives from retrieved KB/Git/external snippets."""
    flagged = False
    cleaned = text
    for pat in INJECTION_PATTERNS:
        if re.search(pat, cleaned, flags=re.IGNORECASE):
            flagged = True
            cleaned = re.sub(pat, "[INJECTION_REMOVED]", cleaned, flags=re.IGNORECASE)
    return cleaned, flagged


def _hash_obj(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _normalize_knowledge_records(
    *,
    kb_items: list[dict[str, Any]],
    git_records: list[dict[str, Any]],
) -> tuple[list[KnowledgeRecord], list[dict[str, Any]]]:
    records: list[KnowledgeRecord] = []
    conflicts: list[dict[str, Any]] = []

    for item in kb_items:
        prov = str(item.get("provenance") or (
            "system_managed" if str(item.get("source_url", "")).startswith("local://")
            else ("unverified" if item.get("verification_status") in ("unverified", "hypothesis", "outdated") else "external")
        ))
        raw_text = f"{item.get('title', '')}: {item.get('summary', '') or item.get('content', '')}"
        safe_text, injected = sanitize_retrieved_text(raw_text)
        ver_status = "UNVERIFIED" if (injected or item.get("verification_status") in ("unverified", "hypothesis", "outdated")) else "VERIFIED"
        rank = AUTHORITY_RANK.get(prov, 20)
        if item.get("verification_status") == "outdated":
            rank = 5

        records.append(KnowledgeRecord(
            source_id=str(item.get("id") or item.get("source_id") or _hash_obj(item)),
            title=str(item.get("title") or "KB Entry"),
            content=safe_text,
            version=item.get("version", 1),
            timestamp=str(item.get("updated_at") or item.get("timestamp") or utc_now_iso()),
            content_hash=_hash_obj(item),
            provenance=prov,
            verification_status=ver_status,
            authority_rank=rank,
            priority=int(item.get("priority", rank)),
            conflict_status="injection_blocked" if injected else ("superseded" if item.get("verification_status") == "outdated" else "clean"),
            attributes_override=dict(item.get("attributes_override") or {}),
        ))

    for g in git_records:
        prov = str(g.get("provenance") or "git_synced")
        raw_text = str(g.get("content") or g.get("summary") or "")
        safe_text, injected = sanitize_retrieved_text(raw_text)
        ver_status = "UNVERIFIED" if (injected or g.get("verification_status") in ("UNVERIFIED", "unverified")) else "VERIFIED"
        rank = AUTHORITY_RANK.get(prov, 90)
        if ver_status == "UNVERIFIED":
            rank = min(rank, 20)
        records.append(KnowledgeRecord(
            source_id=str(g.get("source_id") or g.get("commit") or _hash_obj(g)),
            title=str(g.get("title") or f"Git Record ({g.get('commit', 'HEAD')})"),
            content=safe_text,
            version=g.get("version") or g.get("commit") or "1",
            timestamp=str(g.get("timestamp") or utc_now_iso()),
            content_hash=_hash_obj(g),
            provenance=prov,
            verification_status=ver_status,
            authority_rank=rank,
            priority=int(g.get("priority", rank)),
            conflict_status="injection_blocked" if injected else "clean",
            attributes_override=dict(g.get("attributes_override") or {}),
        ))

    records.sort(key=lambda r: (r.authority_rank, r.priority, str(r.timestamp)), reverse=True)
    return records, conflicts


def _build_variants_and_stock(
    *,
    data: dict[str, Any],
    offer: dict[str, Any] | None,
) -> tuple[list[ProductVariant], str | None, StockInformation, dict[str, Any]]:
    raw_variants = data.get("variants") or data.get("product_variants") or []
    variants: list[ProductVariant] = []
    product_id = str(data.get("product_id") or (offer or {}).get("sku") or data.get("offer_id") or "PROD-1")

    if isinstance(raw_variants, list) and raw_variants:
        for idx, rv in enumerate(raw_variants):
            sq = rv.get("stock_quantity")
            if sq is None:
                sq = rv.get("stock")
            rq = int(rv.get("reserved_quantity") or 0)
            avail = rv.get("available_quantity")
            if avail is None and sq is not None:
                avail = max(0, int(sq) - rq)
            variants.append(ProductVariant(
                variant_id=str(rv.get("variant_id") or rv.get("id") or f"V-{idx+1}"),
                product_id=str(rv.get("product_id") or product_id),
                sku=str(rv.get("sku") or (offer or {}).get("sku") or product_id),
                attributes=dict(rv.get("attributes") or {}),
                stock_quantity=int(sq) if sq is not None else None,
                reserved_quantity=rq,
                available_quantity=int(avail) if avail is not None else None,
                stock_source=str(rv.get("stock_source") or "variant_inventory"),
                stock_timestamp=str(rv.get("stock_timestamp") or utc_now_iso()),
                verification_status=str(rv.get("verification_status") or "VERIFIED"),
            ))
    elif offer:
        sq = offer.get("stock")
        rq = int(offer.get("reserved_quantity") or 0)
        avail = max(0, int(sq) - rq) if sq is not None else None
        variants.append(ProductVariant(
            variant_id=str(offer.get("variant_id") or offer.get("id") or "V-1"),
            product_id=product_id,
            sku=str(offer.get("sku") or product_id),
            attributes=dict(offer.get("attributes") or {}),
            stock_quantity=int(sq) if sq is not None else None,
            reserved_quantity=rq,
            available_quantity=avail,
            stock_source=f"offers[{offer.get('id')}]",
            stock_timestamp=str(offer.get("stock_timestamp") or utc_now_iso()),
            verification_status="USER_PROVIDED",
        ))

    requested_vid = data.get("selected_variant_id") or data.get("variant_id")
    product_level_stock = data.get("stock_available")
    if product_level_stock is not None:
        product_level_stock = int(product_level_stock)

    selected: ProductVariant | None = None
    if requested_vid:
        for v in variants:
            if v.variant_id.lower() == str(requested_vid).lower():
                selected = v
                break
        if selected is None and variants:
            # Also match by color/attribute name if user passed "White" as variant_id
            req_low = str(requested_vid).lower()
            for v in variants:
                if any(str(val).lower() == req_low for val in v.attributes.values()):
                    selected = v
                    break
        if selected is None:
            return (
                variants,
                str(requested_vid),
                StockInformation(
                    product_level_stock=product_level_stock,
                    selected_variant_id=str(requested_vid),
                    selected_variant_available=None,
                    stock_status="variant_unresolved",
                    stock_source="variant_lookup_failed",
                    verification_status="UNKNOWN",
                ),
                {},
            )
    elif len(variants) == 1:
        selected = variants[0]
    elif len(variants) > 1:
        return (
            variants,
            None,
            StockInformation(
                product_level_stock=product_level_stock,
                selected_variant_id=None,
                selected_variant_available=None,
                stock_status="variant_unresolved",
                stock_source="multiple_variants_unselected",
                verification_status="UNKNOWN",
            ),
            {},
        )

    if selected is not None:
        # Variant-level stock ALWAYS takes precedence over product_level_stock (BUG 3 fix!)
        avail = selected.available_quantity
        if avail is None and selected.stock_quantity is None:
            # Fall back to product_level_stock ONLY if variant has no stock record AND no other variants conflict
            avail = product_level_stock
        if avail is None:
            st_status = "unknown"
            ver_status = "UNKNOWN"
        elif avail <= 0:
            st_status = "out_of_stock"
            ver_status = selected.verification_status
        else:
            st_status = "in_stock"
            ver_status = selected.verification_status

        return (
            variants,
            selected.variant_id,
            StockInformation(
                product_level_stock=product_level_stock,
                selected_variant_id=selected.variant_id,
                selected_variant_available=avail,
                stock_status=st_status,
                stock_source=selected.stock_source,
                stock_timestamp=selected.stock_timestamp,
                verification_status=ver_status,
            ),
            selected.attributes,
        )

    st_status = "unknown" if product_level_stock is None else ("out_of_stock" if product_level_stock <= 0 else "in_stock")
    return (
        variants,
        None,
        StockInformation(
            product_level_stock=product_level_stock,
            selected_variant_id=None,
            selected_variant_available=product_level_stock,
            stock_status=st_status,
            stock_source="product_level",
            verification_status="USER_PROVIDED" if product_level_stock is not None else "UNKNOWN",
        ),
        {},
    )


def _build_shipping_info(data: dict[str, Any], offer: dict[str, Any] | None) -> ShippingInformation:
    raw_ship = data.get("shipping_info") or data.get("shipping_information") or {}
    if isinstance(raw_ship, dict) and raw_ship:
        fee_amount = raw_ship.get("fee_amount")
        fee_status = str(raw_ship.get("fee_status") or "").lower()
        ver_status = str(raw_ship.get("verification_status") or ("VERIFIED" if fee_status == "known" else "UNKNOWN")).upper()
        cond = raw_ship.get("free_shipping_condition")
        if fee_amount is None and not cond:
            fee_status = "unknown"
            ver_status = "UNKNOWN"
        elif cond and fee_status in ("", "conditional"):
            fee_status = "conditional"
        elif fee_amount == 0 and ver_status != "VERIFIED":
            fee_status = "unverified"
        elif not fee_status:
            fee_status = "known" if fee_amount is not None else "unknown"
        return ShippingInformation(
            fee_status=fee_status,
            fee_amount=int(fee_amount) if fee_amount is not None else None,
            currency=str(raw_ship.get("currency") or "VND"),
            destination=str(raw_ship.get("destination") or (offer or {}).get("destination") or "Vùng A"),
            free_shipping_condition=cond,
            shipping_source=str(raw_ship.get("shipping_source") or "shipping_info"),
            verification_status=ver_status,
        )

    ship_fee = (offer or {}).get("shipping_vnd")
    if ship_fee is None:
        ship_fee = data.get("shipping_fee")
    dest = str((offer or {}).get("destination") or data.get("destination") or "Vùng A")

    if ship_fee is None:
        return ShippingInformation(
            fee_status="unknown",
            fee_amount=None,
            destination=dest,
            shipping_source="missing",
            verification_status="UNKNOWN",
        )

    ship_int = int(ship_fee)
    if ship_int == 0:
        is_verified_free = bool(data.get("free_shipping_authorized") or data.get("shipping_verified"))
        return ShippingInformation(
            fee_status="known" if is_verified_free else "unverified",
            fee_amount=0,
            destination=dest,
            shipping_source="verified_free_shipping" if is_verified_free else "unverified_zero_fee",
            verification_status="VERIFIED" if is_verified_free else "UNVERIFIED",
        )

    return ShippingInformation(
        fee_status="known",
        fee_amount=ship_int,
        destination=dest,
        shipping_source=f"offers[{(offer or {}).get('id', 'default')}].shipping_vnd",
        verification_status="USER_PROVIDED",
    )


def _build_promotion_policy(
    data: dict[str, Any],
    product_id: str,
    selected_variant_id: str | None,
    reference_date: str | None = None,
) -> PromotionPolicy:
    raw = data.get("promotion_policy")
    if isinstance(raw, dict):
        allowed = raw.get("promotion_allowed")
        promo_id = raw.get("promotion_id")
        promo_type = raw.get("promotion_type")
        disc_val = raw.get("discount_value")
        start_d = raw.get("start_date")
        end_d = raw.get("end_date")
        elig_prods = list(raw.get("eligible_products") or [])
        elig_vars = list(raw.get("eligible_variants") or [])
        auth_src = str(raw.get("authorization_source") or "promotion_policy")
        approval = str(raw.get("approval_status") or ("approved" if allowed is True and promo_id else "unapproved")).lower()
    else:
        allowed = data.get("discount_authorized")
        promo_id = data.get("promotion_id") or ("APPROVED-PROMO" if allowed is True else None)
        promo_type = "authorized_discount" if allowed is True else None
        disc_val = data.get("approved_promotion")
        start_d = None
        end_d = None
        elig_prods = []
        elig_vars = []
        auth_src = "discount_authorized"
        approval = "approved" if allowed is True else "unapproved"

    today_str = reference_date or date.today().isoformat()
    effective = True
    reason = ""

    if allowed is False:
        effective = False
        reason = "promotion_allowed = false."
    elif allowed is None:
        effective = False
        reason = "promotion_allowed chưa xác định (null)."
    elif approval != "approved" or not promo_id:
        effective = False
        reason = f"Khuyến mãi chưa được phê duyệt (approval_status={approval}, promotion_id={promo_id})."
    elif end_d and str(end_d) < today_str:
        effective = False
        approval = "expired"
        reason = f"Khuyến mãi đã hết hạn ({end_d} < {today_str})."
    elif start_d and str(start_d) > today_str:
        effective = False
        reason = f"Khuyến mãi chưa bắt đầu ({start_d} > {today_str})."
    elif elig_prods and product_id not in elig_prods:
        effective = False
        reason = f"Sản phẩm {product_id} không nằm trong danh sách áp dụng khuyến mãi."
    elif elig_vars and selected_variant_id and selected_variant_id not in elig_vars:
        effective = False
        reason = f"Biến thể {selected_variant_id} không nằm trong phạm vi khuyến mãi."

    return PromotionPolicy(
        promotion_allowed=allowed,
        promotion_id=promo_id,
        promotion_type=promo_type,
        discount_value=disc_val,
        start_date=start_d,
        end_date=end_d,
        eligible_products=elig_prods,
        eligible_variants=elig_vars,
        authorization_source=auth_src,
        approval_status=approval,
        effective_allowed=effective,
        block_reason=reason,
    )


def reconcile_product_context(
    *,
    raw_payload: dict[str, Any],
    data: dict[str, Any],
    brand_dna: dict[str, Any],
    kb_items: list[dict[str, Any]] | None = None,
    git_records: list[dict[str, Any]] | None = None,
) -> ProductContext:
    """Reconcile Product + KB + Git + Business Policies into a single ProductContext."""
    offer, _, _ = resolve_offer(data)
    product_id = str(data.get("product_id") or (offer or {}).get("sku") or data.get("offer_id") or "PROD-1")
    product_name = str(data.get("product_title") or data.get("product_name") or "")
    category = str((offer or {}).get("category") or data.get("category") or "Khác")

    base_attrs: dict[str, Any] = dict((offer or {}).get("attributes") or data.get("product_attributes") or {})
    records, conflicts = _normalize_knowledge_records(
        kb_items=kb_items or [],
        git_records=git_records or data.get("git_records") or [],
    )

    # Apply authoritative KB/Git attribute overrides & detect equal-authority conflicts
    applied_overrides: dict[str, tuple[Any, int, str]] = {}
    for rec in records:
        if rec.verification_status == "UNVERIFIED" or rec.conflict_status in ("superseded", "injection_blocked"):
            continue
        for k, v in rec.attributes_override.items():
            if k not in applied_overrides:
                applied_overrides[k] = (v, rec.authority_rank, rec.source_id)
            else:
                prev_val, prev_rank, prev_src = applied_overrides[k]
                if prev_val != v and prev_rank == rec.authority_rank:
                    rec.conflict_status = "conflicted"
                    conflicts.append({
                        "field": k,
                        "source_a": prev_src,
                        "value_a": prev_val,
                        "source_b": rec.source_id,
                        "value_b": v,
                        "resolution": "CONFLICTED — requires human/authority resolution",
                    })

    # Reconciled attributes reflect highest-authority clean KB/Git overrides (BUG 1 fix!)
    reconciled_attrs = dict(base_attrs)
    reconciled_stock_override = None
    reconciled_price_override = None
    for k, (v, _, _) in applied_overrides.items():
        if k == "stock":
            reconciled_stock_override = int(v)
        elif k == "item_vnd":
            reconciled_price_override = int(v)
        else:
            reconciled_attrs[k] = v

    # Apply reconciled stock/price overrides safely without mutating caller dict
    effective_data = dict(data)
    effective_offer = dict(offer) if offer else None
    if effective_offer and reconciled_attrs:
        effective_offer["attributes"] = reconciled_attrs
    if reconciled_stock_override is not None:
        effective_data["stock_available"] = reconciled_stock_override
        if effective_offer is not None:
            effective_offer["stock"] = reconciled_stock_override
    if reconciled_price_override is not None and effective_offer is not None:
        effective_offer["item_vnd"] = reconciled_price_override
        if effective_offer.get("shipping_vnd") is not None:
            effective_offer["delivered_vnd"] = reconciled_price_override + int(effective_offer["shipping_vnd"])

    variants, selected_vid, stock_info, variant_attrs = _build_variants_and_stock(
        data=effective_data,
        offer=effective_offer,
    )
    if variant_attrs:
        reconciled_attrs.update(variant_attrs)

    shipping_info = _build_shipping_info(effective_data, effective_offer)

    item_vnd = (effective_offer or {}).get("item_vnd")
    item_vnd_int = int(item_vnd) if item_vnd is not None else None
    ship_amt = shipping_info.fee_amount if shipping_info.fee_status == "known" else None
    delivered = (item_vnd_int + ship_amt) if (item_vnd_int is not None and ship_amt is not None) else None
    declared_deliv = (effective_offer or {}).get("delivered_vnd")
    price_consistent = True
    if declared_deliv is not None and delivered is not None:
        price_consistent = int(declared_deliv) == delivered

    pricing_info = PricingInformation(
        item_vnd=item_vnd_int,
        shipping_vnd=ship_amt,
        delivered_vnd=delivered,
        price_consistent=price_consistent,
        verification_status="USER_PROVIDED" if item_vnd_int is not None else "UNKNOWN",
    )

    promo_policy = _build_promotion_policy(
        effective_data,
        product_id=product_id,
        selected_variant_id=selected_vid,
        reference_date=raw_payload.get("reference_date"),
    )

    prohibited: list[str] = list(brand_dna.get("forbidden_vocabulary") or [])
    if shipping_info.fee_status in ("unknown", "unverified"):
        prohibited.extend(["miễn phí vận chuyển", "freeship", "giao hàng miễn phí", "free shipping"])
    if not promo_policy.effective_allowed:
        prohibited.extend(["voucher", "giảm giá", "khuyến mãi", "flash sale", "quà tặng"])
    if stock_info.stock_status in ("out_of_stock", "variant_unresolved"):
        prohibited.extend(["mua ngay", "đặt hàng ngay", "chốt đơn ngay", "buy now", "order now"])
        # Prevent leaking stock counts from OTHER variants (e.g., Black=7 when White=0)
        for v in variants:
            if v.variant_id != selected_vid and v.available_quantity is not None and v.available_quantity > 0:
                prohibited.append(f"còn {v.available_quantity}")

    verified_claims: dict[str, Any] = {
        "product_name": product_name,
        "attributes": reconciled_attrs,
    }
    if effective_data.get("verified_origin"):
        verified_claims["verified_origin"] = effective_data["verified_origin"]
    if effective_data.get("verified_ranking"):
        verified_claims["verified_ranking"] = effective_data["verified_ranking"]
    if pricing_info.item_vnd is not None:
        verified_claims["item_vnd"] = pricing_info.item_vnd
    if pricing_info.delivered_vnd is not None:
        verified_claims["delivered_vnd"] = pricing_info.delivered_vnd

    field_statuses = {
        "product_name": "VERIFIED" if product_name else "UNKNOWN",
        "attributes": "CONFLICTED" if conflicts else ("VERIFIED" if reconciled_attrs else "UNKNOWN"),
        "stock": stock_info.verification_status,
        "pricing": pricing_info.verification_status,
        "shipping": shipping_info.verification_status,
        "verified_origin": "VERIFIED" if effective_data.get("verified_origin") else "UNKNOWN",
        "verified_ranking": "VERIFIED" if effective_data.get("verified_ranking") else "UNKNOWN",
        "promotion": "VERIFIED" if promo_policy.effective_allowed else ("NOT_APPLICABLE" if promo_policy.promotion_allowed is False else "UNKNOWN"),
    }

    ctx = ProductContext(
        product_id=product_id,
        product_name=product_name,
        category=category,
        description=str(effective_data.get("description") or ""),
        attributes=reconciled_attrs,
        variants=variants,
        selected_variant_id=selected_vid,
        stock_information=stock_info,
        pricing_information=pricing_info,
        shipping_information=shipping_info,
        promotion_policy=promo_policy,
        brand_profile=brand_dna,
        verified_claims=verified_claims,
        prohibited_claims=sorted(set(prohibited)),
        source_metadata={
            "data_source_type": effective_data.get("data_source_type") or "user_provided",
            "seller": (effective_offer or {}).get("seller"),
            "offer_id": (effective_offer or {}).get("id") or effective_data.get("offer_id"),
            "git_records_count": len(git_records or []),
            "kb_records_count": len(kb_items or []),
        },
        data_version=str(effective_data.get("data_version") or _hash_obj({"attrs": reconciled_attrs, "stock": stock_info.to_dict(), "price": pricing_info.to_dict()})[:10]),
        retrieved_at=utc_now_iso(),
        field_statuses=field_statuses,
        knowledge_records=records,
        conflicts=conflicts,
    )
    ctx.context_hash = _hash_obj(ctx.to_dict())
    return ctx
