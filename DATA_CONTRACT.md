# DATA CONTRACT – SINGLE SOURCE OF TRUTH (`ProductContext`)

**Định nghĩa schema:** [shared/schemas/product_context.py](file:///Users/dangngo/Documents/g8%20agent/shared/schemas/product_context.py)  
**Bộ đối chiếu:** [services/reconciliation/reconciler.py](file:///Users/dangngo/Documents/g8%20agent/services/reconciliation/reconciler.py)

Mọi Sub-Agent (`Product Description`, `Copywriter`, `Visual Designer`, `Video Scriptwriter`, `Brand Guardian`) và `NeferAIBrain` đều nhận chung một đối tượng `ProductContext` duy nhất:

- `product_id`, `product_name`, `category`, `description`, `attributes` (đã hợp nhất với KB/Git theo Authority Rank).
- `variants[]`: danh sách `ProductVariant` (`variant_id`, `product_id`, `sku`, `attributes`, `stock_quantity`, `reserved_quantity`, `available_quantity`, `stock_source`, `stock_timestamp`, `verification_status`).
- `selected_variant_id`: biến thể đang xử lý.
- `stock_information`: tách biệt `product_level_stock` và `selected_variant_available`, `stock_status` (`in_stock` | `out_of_stock` | `unknown` | `variant_unresolved`).
- `pricing_information`: `item_vnd`, `shipping_vnd`, `delivered_vnd`, `price_consistent`, `verification_status`.
- `shipping_information`: `fee_status` (`known` | `unknown` | `conditional` | `unverified`), `fee_amount`, `destination`, `free_shipping_condition`, `shipping_source`, `verification_status`.
- `promotion_policy`: `promotion_allowed`, `promotion_id`, `discount_value`, `start_date`, `end_date`, `eligible_products`, `eligible_variants`, `approval_status`, `effective_allowed`, `block_reason`.
- `brand_profile`, `verified_claims`, `prohibited_claims`, `knowledge_records[]`, `conflicts[]`, `field_statuses` (`VERIFIED` | `USER_PROVIDED` | `UNKNOWN` | `UNVERIFIED` | `CONFLICTED` | `NOT_APPLICABLE`), `data_version`, `retrieved_at`, `context_hash`.
