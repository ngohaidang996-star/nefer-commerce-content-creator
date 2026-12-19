# AGENT ARCHITECTURE – NEFER CONTENT INTELLIGENCE

**Mã Agent:** `NEFER CONTENT INTELLIGENCE`  
**Giao diện Studio:** `NEFER AI CONTENT STUDIO`  
**Vai trò trong Nefer Commerce:** Bộ phận Tăng trưởng – Chuyên môn sáng tạo nội dung đa ngành, tiếp nhận dữ liệu từ Catalog & Marketing, tự rà soát qua Brand Guardian và bàn giao cho **Risk & Compliance** / **Nefer Director**.

---

## 1. Kiến trúc tổng thể (System Topology)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    NEFER AI CONTENT STUDIO (apps/web)                   │
│  Dashboard │ Product │ Campaign │ Content │ Creative │ AI Org │ QC │ Export │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │ HTTP JSON / Trace Events
┌───────────────────────────────────▼─────────────────────────────────────┐
│                        REST API LAYER (apps/api)                        │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────┐
│           ORCHESTRATOR: NEFER CONTENT INTELLIGENCE (agents/)            │
│  1. Input Normalizer & Missing-Data Gate (case_id, request, data)       │
│  2. Deterministic Commerce Guard (offer_id, price+shipping, stock==0)   │
│  3. Skill Router (chọn đúng skill theo intent, không gọi máy móc)       │
│  4. Hub Model Router (antigravity-hub-bridge: live / honest demo)       │
└───┬─────────────┬──────────────┬──────────────┬─────────────┬───────────┘
    │             │              │              │             │
    ▼             ▼              ▼              ▼             ▼
┌────────┐  ┌──────────┐  ┌───────────┐  ┌───────────┐  ┌──────────────┐
│Product │  │Copywriter│  │  Visual   │  │   Video   │  │    Brand     │
│Desc.   │  │(A/B +    │  │ Designer  │  │Script-    │  │  Guardian    │
│Agent   │  │Platform) │  │  Agent    │  │writer     │  │   Agent      │
└────┬───┘  └────┬─────┘  └─────┬─────┘  └─────┬─────┘  └──────┬───────┘
     │           │              │              │               │
     └───────────┴──────────────┴──────────────┴───────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────┐
│              SERVICES & DATA CONTRACT LAYER (services/, shared/)        │
│  Product Data │ Brand DNA │ Market Research │ Multi-Platform │ Compliance │
│  Evidence Ledger (source, timestamp, verification_status, confidence)   │
└───────────────────────────────────┬─────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼─────────────────────────────────────┐
│        EXISTING AI COLLABORATION HUB BRIDGE (127.0.0.1:3456)            │
│  /api/bridge/* (dùng Hub hiện có, tự fallback nếu offline/no-live-key)  │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Orchestrator & Quy tắc điều phối (`agents/content_creator/`)

1. **Chuẩn hóa & Kiểm tra đầu vào (`schemas.py`, `state.py`):**
   - Nhận `case_id`, `request`, `data` (hoặc payload mở rộng từ Product Workspace / Upload JSON / CSV / DOCX).
   - Xác thực `offer_id` khớp trong `offers[]`, đối chiếu biến thể (`attributes`), tách dữ liệu theo phân loại tin cậy: `verified_data`, `user_provided`, `external_research`, `simulated_data`, `unverified_claims`.
   - Nếu thiếu trường bắt buộc (`offer_id`, `product_title`, `offers` hợp lệ, hoặc `item_vnd`/`shipping_vnd`), dừng sớm và trả `status = "needs_data"` cùng danh sách trường cần bổ sung.
2. **Phép tính tất định (Deterministic Tools):**
   - `delivered_vnd = item_vnd + shipping_vnd` cho đúng `destination` và `seller`. Phát hiện nếu payload truyền vào có `delivered_vnd != item_vnd + shipping_vnd` (cảnh báo sai lệch dữ liệu nguồn).
   - Kiểm tra tồn kho: `effective_stock = min(stock_available, offer.stock)`. Nếu `effective_stock <= 0`, gắn cờ `out_of_stock = True` cho toàn bộ nhánh con.
3. **Điều phối có điều kiện 5 Sub-Agents (`orchestrator.py`):**
   - **Luôn gọi khi đủ dữ liệu:** `Product Description` -> `Copywriter` -> `Brand Guardian`.
   - **Chỉ gọi khi yêu cầu hoặc brief có đề cập hình ảnh / campaign đầy đủ:** `Visual Designer`.
   - **Chỉ gọi khi yêu cầu hoặc brief có đề cập video / storyboard / campaign đầy đủ:** `Video Scriptwriter`.
   - Không ép mọi yêu cầu đơn giản đi qua cả 5 sub-agents.
4. **Tích hợp AI Collaboration Hub (`integrations/ai_collaboration_hub/`):**
   - Kết nối trực tiếp tới `http://127.0.0.1:3456/api/bridge/*` với Bearer token từ `~/.gemini/ai-collab-bridge.token`.
   - Tự đánh giá `liveProvidersCount` trước khi gọi: nếu `liveProvidersCount > 0` thì điều phối các model phù hợp theo vai trò (Research/Creative/Critic/QC); nếu `0` thì chạy chế độ nội bộ + đánh dấu rõ ràng `hub_mode = "demo_sandbox"` trong trace, tuyệt đối không giả lập trạng thái live API.

---

## 3. Đặc tả 5 Sub-Agents (`sub_agents/`)

| Sub-agent | Điều kiện kích hoạt | Đầu vào được đọc | Đầu ra & Quy tắc cứng |
| :--- | :--- | :--- | :--- |
| **1. Product Description** | Đủ hồ sơ sản phẩm (`offer_id`, `offers[]`) | `product_title`, `category`, `attributes`, `offers[matched]`, `verified_origin` | Chọn đúng thuộc tính theo ngành (Thời trang: size/màu/chất liệu; Điện tử: mã máy/dung lượng/kết nối; Gia dụng: kích thước/số món; Thực phẩm/Làm đẹp/Thể thao/Lifestyle). Không lấy dữ liệu từ SKU khác. |
| **2. Copywriter** | Có yêu cầu viết quảng cáo / mô tả / đa kênh | Output từ Product Description, `audience`, `brief`, `brand_dna`, `platform`, `stock` | Bắt buộc sinh **2 phiên bản `ad_A` (tính năng/lợi ích hoặc thuộc tính) và `ad_B` (tổng giá giao vùng nhận hoặc tình huống sử dụng)** + giải thích giả thuyết A/B (không tự tuyên bố mẫu thắng khi chưa có dữ liệu chạy thật). Điều chỉnh cấu trúc thật sự cho từng nền tảng. |
| **3. Visual Designer** | Yêu cầu có ảnh / visual / campaign | `product_title`, `attributes`, `brand_dna`, `stock`, `discount_authorized`, `image_tool_status` | Xuất `visual_brief` (concept, layout, màu sắc, visual hierarchy, text overlay, asset requirements) + `image_prompt`. Nếu không có công cụ tạo ảnh live, tạo preview wireframe/asset cục bộ có nhãn `brief_only` và ghi rõ trạng thái chưa có engine tạo ảnh AI ngoài. |
| **4. Video Scriptwriter** | Yêu cầu có video / storyboard / campaign | `product_title`, `attributes`, `duration` (15s/30s/60s), `audience`, `stock`, `discount_authorized` | Xuất `video_storyboard` gồm Concept, Hook, từng cảnh (`scene`, `duration_sec`, `shot_type`, `visual_direction`, `voice_over`, `on_screen_text`), CTA và `total_duration_sec` khớp chính xác tổng thời lượng cảnh. Không tạo review giả. |
| **5. Brand Guardian** | Luôn chạy cuối trước khi xuất kết quả | Toàn bộ bản nháp (`listing`, `ad_A`, `ad_B`, `platform_versions`, `visual_brief`, `video_storyboard`) + hồ sơ gốc | Tách từng tuyên bố -> đối chiếu trường nguồn. Chặn: (a) xuất xứ/xếp hạng khi `null`, (b) voucher/giảm giá khi `discount_authorized == false`, (c) lời thúc giục mua ngay khi `stock == 0`, (d) giá/phí/biến thể sai lệch, (e) từ cấm trong Brand DNA. Trả `claims_and_sources`, `blocked_claims` (lý do + câu thay thế), và `quality_assessment` (7 tiêu chí). |

---

## 4. Hợp đồng đầu ra chuẩn (Output Contract)

```json
{
  "case_id": "CC1",
  "agent": "Content Creator Agent",
  "status": "draft",
  "decision": "Gửi hai mẫu để kiểm tra trước khi đăng.",
  "evidence": ["offers[0].id=O1", "product_title", "offers[0].attributes", "offers[0].delivered_vnd"],
  "handoff_to": "Risk & Compliance",
  "output": {
    "listing_title": "...",
    "listing_description": "...",
    "ad_A": "...",
    "ad_B": "...",
    "ab_rationale": {},
    "platform_versions": [],
    "visual_brief": null,
    "image_prompt": null,
    "video_storyboard": null,
    "claims_and_sources": [],
    "blocked_claims": [],
    "quality_assessment": null
  },
  "trace": {
    "sub_agents_called": [],
    "skills_used": [],
    "hub_collaboration": {},
    "data_provenance": {}
  }
}
```

Trạng thái hợp lệ: `draft` | `needs_data` | `needs_approval` | `escalate` | `blocked`.
