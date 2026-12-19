# CONTENT WORKFLOW

```text
Input (case_id, request, data)
  │
  ▼
[1] Normalize & Validate (offer_id, offers[], item_vnd + shipping_vnd, stock)
  ├─ Thiếu dữ liệu bắt buộc ──▶ status="needs_data", handoff_to="Marketing"
  ▼
[2] Intent & Skill Router + Hub Collaboration (live / demo_sandbox / local_fallback)
  │
  ▼
[3] Product Description (xác minh biến thể theo ngành)
  │
  ▼
[4] Copywriter (A/B Ads + Rationale + Multi-Platform + Campaign Calendar)
  │
  ├──(nếu yêu cầu ảnh/campaign)──▶ [5a] Visual Designer (Brief + Prompt + Wireframe)
  ├──(nếu yêu cầu video/campaign)─▶ [5b] Video Scriptwriter (15s/30s/60s Storyboard)
  │
  ▼
[6] Brand Guardian (đối chiếu từng tuyên bố, chặn vượt quyền/stock=0, chấm điểm 7 trục)
  │
  ▼
Output Contract + Risk & Compliance Handoff Packet
```
