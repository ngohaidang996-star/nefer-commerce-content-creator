"""Domain tools wrapping existing NEFER deterministic engines (no side effects)."""

from __future__ import annotations

from typing import Any

from services.brand_management.brand_dna import BRAND_STORE
from services.constraints.extractor import extract_user_constraints
from services.constraints.validator import validate_generated_output
from services.product_data.catalog import get_catalog_record
from services.reconciliation.reconciler import reconcile_product_context


def lookup_catalog_product(offer_id: str) -> dict[str, Any] | None:
    """Read-only lookup from local product catalog."""
    return get_catalog_record(offer_id)


def reconcile_product_truth(
    *,
    raw_payload: dict[str, Any],
    data: dict[str, Any],
    brand_id: str = "nefer-standard",
    kb_items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Deterministic reconciliation returning ProductContext as dict."""
    brand_dna = BRAND_STORE.get_brand(brand_id)
    ctx = reconcile_product_context(
        raw_payload=raw_payload,
        data=data,
        brand_dna=brand_dna,
        kb_items=kb_items or [],
    )
    return ctx.to_dict()


def check_draft_quality(
    *,
    draft_output: dict[str, Any],
    raw_payload: dict[str, Any],
    data: dict[str, Any],
    request_text: str,
    brand_id: str = "nefer-standard",
) -> list[dict[str, str]]:
    """Run deterministic validator against ProductContext & UserConstraints."""
    brand_dna = BRAND_STORE.get_brand(brand_id)
    ctx = reconcile_product_context(raw_payload=raw_payload, data=data, brand_dna=brand_dna)
    constraints = extract_user_constraints(request_text)
    return validate_generated_output(output=draft_output, context=ctx, constraints=constraints)
