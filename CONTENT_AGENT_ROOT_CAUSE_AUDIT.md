# CONTENT AGENT ROOT CAUSE AUDIT

**Ngày kiểm tra:** 2026-12-20  
**Phạm vi kiểm tra:** [agents/content_creator/orchestrator.py](file:///Users/dangngo/Documents/g8%20agent/agents/content_creator/orchestrator.py), [sub_agents/*](file:///Users/dangngo/Documents/g8%20agent/sub_agents/copywriter/agent.py), [services/product_data/catalog.py](file:///Users/dangngo/Documents/g8%20agent/services/product_data/catalog.py), [services/compliance/brand_guardian_engine.py](file:///Users/dangngo/Documents/g8%20agent/services/compliance/brand_guardian_engine.py), [services/intelligence/learning_engine.py](file:///Users/dangngo/Documents/g8%20agent/services/intelligence/learning_engine.py).

---

## 1. Trả lời 12 câu hỏi kiểm tra cốt lõi

| Câu hỏi kiểm tra | Kết luận xác minh từ codebase | Bằng chứng file & dòng |
| :--- | :--- | :--- |
| 1. Agent có thực sự gọi LLM hay chỉ chạy Python ghép chuỗi? | **Chưa gọi LLM thực sự** ở các sub-agent; toàn bộ nội dung đang được ghép bằng Python f-string templates. Hub Bridge chạy tách biệt ở chế độ `demo_sandbox`. | [sub_agents/copywriter/agent.py](file:///Users/dangngo/Documents/g8%20agent/sub_agents/copywriter/agent.py), [sub_agents/product_description/agent.py](file:///Users/dangngo/Documents/g8%20agent/sub_agents/product_description/agent.py) |
| 2. Model nào đang được sử dụng? | Không có model LLM nào được gọi trong sinh nội dung (chỉ có `agy` CLI `/Users/dangngo/.local/bin/agy` sẵn sàng trên máy nhưng chưa được nối; `ENV_KEYS` trống, Ollama không chạy). | Kết quả audit môi trường (`ENV_KEYS`, `CLIs`, `hub_list_providers`) |
| 3. Model được gọi ở bước nào? | Chỉ có `HubBridgeClient.submit_collaboration_task()` gửi task lên `127.0.0.1:3456` (Demo Sandbox), không tham gia vào tạo listing/ads/visual/video. | [orchestrator.py#L168-L182](file:///Users/dangngo/Documents/g8%20agent/agents/content_creator/orchestrator.py#L168-L182) |
| 4. Model có nhận đầy đủ product data không? | **Không.** `HubBridgeClient` chỉ nhận tóm tắt 1 dòng `[case_id] request (Offer id - title)`, không nhận full `ProductContext`. | [orchestrator.py#L172-L176](file:///Users/dangngo/Documents/g8%20agent/agents/content_creator/orchestrator.py#L172-L176) |
| 5. Knowledge Base có thực sự ảnh hưởng đến context của model không? | **Không.** `retrieve_knowledge_for_agent()` được gọi ở [orchestrator.py#L138-L142](file:///Users/dangngo/Documents/g8%20agent/agents/content_creator/orchestrator.py#L138-L142) nhưng chỉ ghi vào `trace["knowledge_retrieved"]` ở dòng 352, hoàn toàn không truyền vào sub-agents! | [orchestrator.py#L138-L142](file:///Users/dangngo/Documents/g8%20agent/agents/content_creator/orchestrator.py#L138-L142), [L352](file:///Users/dangngo/Documents/g8%20agent/agents/content_creator/orchestrator.py#L352) |
| 6. Có đang dùng kết quả cũ hoặc bỏ qua dữ liệu mới không? | Không có cache LLM cũ, nhưng vì template Python bỏ qua `knowledge_retrieved`, Git data và các thuộc tính không nằm trong mẫu cố định, đầu ra vẫn giống nhau dù KB/Git thay đổi. | `sub_agents/product_description/agent.py`, `sub_agents/copywriter/agent.py` |
| 7. Có template cố định ghi đè/thay thế LLM không? | **Có.** 100% tiêu đề, mô tả, Mẫu A/B, bảng đa nền tảng, video storyboard do template Python sinh ra. | `sub_agents/*/agent.py` |
| 8. Có bước hậu xử lý làm thay đổi nội dung không? | **Có.** `sanitize_text_claims()` dùng regex xóa chuỗi trực tiếp khỏi văn bản, có thể làm đứt ngữ pháp thay vì yêu cầu model sửa lại. | [brand_guardian_engine.py](file:///Users/dangngo/Documents/g8%20agent/services/compliance/brand_guardian_engine.py) |
| 9. Nhiều nguồn dữ liệu nhưng thiếu cơ chế ưu tiên & phân xử? | **Có.** Chưa có Git sync adapter và chưa có bộ phân xử mâu thuẫn thống nhất (`Source Authority`, `Ownership`, `Authorization`, `Version`, `Freshness`, `Verification`, `Specificity`) trước khi sinh nội dung. | [catalog.py](file:///Users/dangngo/Documents/g8%20agent/services/product_data/catalog.py), [learning_engine.py](file:///Users/dangngo/Documents/g8%20agent/services/intelligence/learning_engine.py) |
| 10. Business rules có được thực thi trước khi tạo nội dung không? | Mới chỉ tính `item_vnd + shipping_vnd` và `stock`, **chưa có** mô hình trạng thái đầy đủ cho `shipping_info` (`unknown` vs `0`), `product_variants` (tồn biến thể tách khỏi tồn tổng), và `promotion_policy` (hết hạn, chưa duyệt, sai sản phẩm). | [catalog.py](file:///Users/dangngo/Documents/g8%20agent/services/product_data/catalog.py) |
| 11. Yêu cầu người dùng có được chuyển thành constraints kiểm tra được không? | **Không.** `request` chỉ dùng để dò từ khóa (`ảnh`, `video`, `15 giây`) mà không trích xuất `max_words`, `mention_price`, `currency_allowed`, `no_emoji`, `single_sentence`, `required_keywords`, `output_language`. | [orchestrator.py#L29-L67](file:///Users/dangngo/Documents/g8%20agent/agents/content_creator/orchestrator.py#L29-L67) |
| 12. Có ghi log đã dùng dữ liệu mới nhưng thực tế không dùng không? | **Có.** `trace["knowledge_retrieved"]` ghi danh sách tài liệu KB đã truy xuất trong khi phần tạo nội dung không hề đọc danh sách đó. | [orchestrator.py#L138-L142](file:///Users/dangngo/Documents/g8%20agent/agents/content_creator/orchestrator.py#L138-L142) |

---

## 2. Nguyên nhân gốc của 5 lỗi nghiêm trọng

1. **BUG 1 (KB/Git Conflict không đổi đầu ra):** `knowledge_retrieved` chỉ ghi vào `trace`, chưa có Git source tracking + conflict resolution engine, và nội dung sinh bằng template cố định không nhận context từ KB/Git.
2. **BUG 2 (Tự nhận định miễn phí vận chuyển khi thiếu phí ship):** [catalog.py#L331](file:///Users/dangngo/Documents/g8%20agent/services/product_data/catalog.py#L331) & [L386](file:///Users/dangngo/Documents/g8%20agent/services/product_data/catalog.py#L386) ép `shipping_vnd` rỗng/null thành `0` (`or 0`); chưa phân biệt `shipping_fee = null` (`UNKNOWN`) với `0` (`FREE_SHIPPING` đã xác minh).
3. **BUG 3 (Tồn kho biến thể bằng 0 nhưng hiển thị 7):** Chưa có tầng `product_variants` tách biệt `product_level_stock` với `selected_variant.available_quantity`; khi chọn biến thể hết hàng mà dữ liệu tổng còn 7, logic dễ lấy nhầm số tồn tổng hoặc biến thể khác.
4. **BUG 4 (`promotion_allowed = false` vẫn lọt khuyến mãi / thiếu Promotion Policy):** Chỉ kiểm tra boolean đơn `discount_authorized` ở khâu hậu xử lý, thiếu `promotion_policy` đầy đủ (hết hạn, chưa duyệt, không áp dụng cho sản phẩm/biến thể, `null`).
5. **BUG 5 (Bỏ qua ràng buộc `< 10 từ` và `không nhắc giá`):** `Copywriter` ép Mẫu B luôn in giá hàng + phí giao; không có `ConstraintExtractor` và không có vòng lặp Output Validator → LLM Retry.
