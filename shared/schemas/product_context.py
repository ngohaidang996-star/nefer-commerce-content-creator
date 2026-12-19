"""Single Source of Truth Data Contract (ProductContext) for NEFER CONTENT CREATOR."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

FIELD_STATUSES = (
    "VERIFIED",
    "USER_PROVIDED",
    "UNKNOWN",
    "UNVERIFIED",
    "CONFLICTED",
    "NOT_APPLICABLE",
)

PROVENANCE_TYPES = (
    "system_managed",
    "git_synced",
    "user_provided",
    "external",
    "inferred",
    "unverified",
)


@dataclass
class ProductVariant:
    variant_id: str
    product_id: str
    sku: str
    attributes: dict[str, Any]
    stock_quantity: int | None
    reserved_quantity: int = 0
    available_quantity: int | None = None
    stock_source: str = "catalog"
    stock_timestamp: str = ""
    verification_status: str = "USER_PROVIDED"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class StockInformation:
    product_level_stock: int | None
    selected_variant_id: str | None
    selected_variant_available: int | None
    stock_status: str  # in_stock | out_of_stock | unknown | variant_unresolved
    stock_source: str = "catalog"
    stock_timestamp: str = ""
    verification_status: str = "USER_PROVIDED"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ShippingInformation:
    fee_status: str  # known | unknown | conditional | unverified
    fee_amount: int | None
    currency: str = "VND"
    destination: str = "Vùng mặc định"
    free_shipping_condition: str | None = None
    shipping_source: str = "unknown"
    verification_status: str = "UNKNOWN"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PricingInformation:
    item_vnd: int | None
    shipping_vnd: int | None
    delivered_vnd: int | None
    currency: str = "VND"
    price_consistent: bool = True
    verification_status: str = "USER_PROVIDED"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PromotionPolicy:
    promotion_allowed: bool | None
    promotion_id: str | None = None
    promotion_type: str | None = None
    discount_value: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    eligible_products: list[str] = field(default_factory=list)
    eligible_variants: list[str] = field(default_factory=list)
    authorization_source: str = "none"
    approval_status: str = "unapproved"  # approved | unapproved | expired | unknown
    effective_allowed: bool = False
    block_reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class UserConstraints:
    raw_request: str
    max_words: int | None = None
    min_words: int | None = None
    mention_price: bool = True
    currency_allowed: bool = True
    price_reference_allowed: bool = True
    mention_promotion: bool = True
    required_keywords: list[str] = field(default_factory=list)
    forbidden_terms: list[str] = field(default_factory=list)
    output_language: str = "vi"
    allow_emoji: bool = True
    single_sentence: bool = False
    output_format: str = "structured"
    conflicts: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class KnowledgeRecord:
    source_id: str
    title: str
    content: str
    version: int | str
    timestamp: str
    content_hash: str
    provenance: str  # system_managed | git_synced | user_provided | external | inferred | unverified
    verification_status: str
    authority_rank: int
    priority: int
    conflict_status: str = "clean"  # clean | superseded | conflicted | injection_blocked
    attributes_override: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ProductContext:
    product_id: str
    product_name: str
    category: str
    description: str
    attributes: dict[str, Any]
    variants: list[ProductVariant]
    selected_variant_id: str | None
    stock_information: StockInformation
    pricing_information: PricingInformation
    shipping_information: ShippingInformation
    promotion_policy: PromotionPolicy
    brand_profile: dict[str, Any]
    verified_claims: dict[str, Any]
    prohibited_claims: list[str]
    source_metadata: dict[str, Any]
    data_version: str
    retrieved_at: str
    field_statuses: dict[str, str] = field(default_factory=dict)
    knowledge_records: list[KnowledgeRecord] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    context_hash: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "category": self.category,
            "description": self.description,
            "attributes": self.attributes,
            "variants": [v.to_dict() for v in self.variants],
            "selected_variant_id": self.selected_variant_id,
            "stock_information": self.stock_information.to_dict(),
            "pricing_information": self.pricing_information.to_dict(),
            "shipping_information": self.shipping_information.to_dict(),
            "promotion_policy": self.promotion_policy.to_dict(),
            "brand_profile": self.brand_profile,
            "verified_claims": self.verified_claims,
            "prohibited_claims": self.prohibited_claims,
            "source_metadata": self.source_metadata,
            "data_version": self.data_version,
            "retrieved_at": self.retrieved_at,
            "field_statuses": self.field_statuses,
            "knowledge_records": [k.to_dict() for k in self.knowledge_records],
            "conflicts": self.conflicts,
            "context_hash": self.context_hash,
        }
