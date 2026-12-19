# LLM-CENTERED ARCHITECTURE – NEFER CONTENT CREATOR AGENT

## 1. Kiến trúc tổng thể

```text
USER REQUEST
  │
  ▼
[1] INPUT UNDERSTANDING & CONSTRAINT EXTRACTION (services/constraints/extractor.py)
  ├─ Trích xuất: max_words, min_words, mention_price, currency_allowed, mention_promotion,
  │              required_keywords, output_language, allow_emoji, single_sentence, conflicts
  ├─ Nếu conflicts != [] -> status = "invalid_constraints"
  │
  ▼
[2] PRODUCT, KNOWLEDGE & GIT RETRIEVAL + RECONCILIATION (services/reconciliation/reconciler.py)
  ├─ Chuẩn hóa thành Single Source of Truth: ProductContext
  ├─ Lọc prompt injection trên KB/Git retrieved snippets
  ├─ Phân xử xung đột theo Authority Rank (system_managed > git_synced > user_provided > external > unverified)
  ├─ Tính context_hash để hủy cache cũ khi bất kỳ trường nào thay đổi
  │
  ▼
[3] DETERMINISTIC BUSINESS RULES (Shipping, Variant Stock, Promotion Policy)
  ├─ shipping_information: known | unknown | conditional | unverified (null != 0)
  ├─ stock_information: variant-level available_quantity (cấm lấy tồn tổng thay biến thể)
  ├─ promotion_policy: 6 điều kiện (false, null, approval_status, start/end_date, product, variant)
  │
  ▼
[4] LLM REASONING & CONTENT GENERATION (services/llm/brain.py -> ModelRouter)
  ├─ Gửi ProductContext + KnowledgeRecords + GitRecords + UserConstraints + BrandProfile
  ├─ Output JSON Schema nghiêm ngặt (reasoning_summary, listing, ad_A, ad_B, visual, video)
  │
  ▼
[5] OUTPUT VALIDATOR & SELF-CORRECTION RETRY LOOP (services/constraints/validator.py)
  ├─ Kiểm tra: word count, giá/tiền tệ, freeship, stock=0 CTA, rò rỉ biến thể khác, khuyến mãi, emoji, 1 câu, từ khóa, attribute grounding
  ├─ Vi phạm -> gửi danh sách lỗi về LLM tự sửa (tối đa 2 lần retry)
  ├─ Vẫn vi phạm sau retry -> status = "validation_failed" (KHÔNG âm thầm cắt chữ ở Python)
  │
  ▼
[6] 5 SUB-AGENTS SHARING UNIFIED ProductContext & FINAL BRAND GUARDIAN HANDOFF
```

## 2. Phân vai giữa LLM và Python
- **Foundation Model (LLM):** Hiểu ngữ nghĩa yêu cầu, phân tích mâu thuẫn ngữ cảnh, sáng tạo tiêu đề/mô tả/quảng cáo/brief/video và tự sửa lỗi khi nhận feedback từ validator.
- **Python Layer:** Trích xuất & kiểm soát ràng buộc (`count_words`, regex tiền tệ/CTA/khuyến mãi/freeship), phân xử thẩm quyền nguồn (`DataReconciler`), tính toán giá & tồn biến thể, kiểm định schema và ghi execution trace.
