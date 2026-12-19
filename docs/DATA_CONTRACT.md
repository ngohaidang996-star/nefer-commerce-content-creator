# DATA CONTRACT

## Input Contract
- `case_id` (string), `request` (string), `data` (object)
- Bên trong `data`: `offer_id`, `product_title`, `audience`, `verified_ranking`, `verified_origin`, `discount_authorized`, `stock_available`, `brief`, `offers[]` (`id`, `seller`, `category`, `sku`, `attributes`, `item_vnd`, `shipping_vnd`, `delivered_vnd`, `stock`, `destination`).
- Tùy chọn mở rộng: `brand_id`, `platforms[]`, `campaign_objective`, `locale`, `video_duration_sec`, `include_visual`, `include_video`, `include_campaign_plan`, `use_hub`.

## Output Contract
```json
{
  "case_id": "CC1",
  "agent": "Content Creator Agent",
  "status": "draft | needs_data | needs_approval | escalate | blocked",
  "decision": "string",
  "evidence": ["offers[0].id=O1", "product_title", "offers[0].attributes", "offers[0].delivered_vnd"],
  "handoff_to": "Risk & Compliance | Order Manager | Marketing | null",
  "output": {
    "listing_title": "...",
    "listing_description": "...",
    "ad_A": "...",
    "ad_B": "...",
    "ab_rationale": {},
    "platform_versions": [],
    "visual_brief": null,
    "image_prompt": null,
    "generated_asset": null,
    "video_storyboard": null,
    "storyboard": null,
    "campaign_plan": null,
    "claims_and_sources": [],
    "blocked_claims": [],
    "quality_assessment": {}
  },
  "trace": {},
  "risk_compliance_handoff": {}
}
```
